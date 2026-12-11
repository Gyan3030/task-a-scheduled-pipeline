"""Create the source tables and fill them with synthetic data."""
import argparse
import logging
import random
import sys
from datetime import date, timedelta

import psycopg2
from psycopg2.extras import execute_values

log = logging.getLogger("generate_data")

SCHEMA = """
DROP TABLE IF EXISTS orders, customers, products;
CREATE TABLE customers (customer_id int PRIMARY KEY, name text, city text);
CREATE TABLE products (product_id int PRIMARY KEY, category text, price numeric(10,2));
CREATE TABLE orders (
    order_id int PRIMARY KEY,
    customer_id int REFERENCES customers,
    product_id int REFERENCES products,
    quantity int,
    order_date date
);
"""
CITIES = ["Delhi", "Mumbai", "Pune", "Jaipur", "Chennai"]
CATEGORIES = ["books", "electronics", "grocery", "clothing"]


def make_rows(n_customers, n_products, n_orders, days, seed):
    """Return (customers, products, orders). Orders span the last `days` days."""
    rng = random.Random(seed)
    customers = [(i, f"customer_{i}", rng.choice(CITIES)) for i in range(1, n_customers + 1)]
    products = [(i, rng.choice(CATEGORIES), rng.randint(5000, 500000) / 100)
                for i in range(1, n_products + 1)]
    orders = [(i, rng.randint(1, n_customers), rng.randint(1, n_products), rng.randint(1, 5),
               date.today() - timedelta(days=rng.randrange(days)))
              for i in range(1, n_orders + 1)]
    return customers, products, orders


def load(customers, products, orders):
    """Recreate the tables and insert all rows in one transaction."""
    # Connection settings come from the PG* environment variables.
    conn = psycopg2.connect("")
    try:
        with conn, conn.cursor() as cur:
            cur.execute(SCHEMA)
            for table, rows in (("customers", customers), ("products", products), ("orders", orders)):
                execute_values(cur, f"INSERT INTO {table} VALUES %s", rows)
                log.info("loaded %d rows into %s", len(rows), table)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--customers", type=int, default=1000)
    parser.add_argument("--products", type=int, default=200)
    parser.add_argument("--orders", type=int, default=5000)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    load(*make_rows(args.customers, args.products, args.orders, args.days, args.seed))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        main()
    except Exception:
        log.exception("data generation failed")
        sys.exit(1)
