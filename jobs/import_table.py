"""Copy one source table into <data_dir>/raw/<batch_date>/<table>/data.parquet."""
import argparse
import logging
import os
import sys
from datetime import date
from pathlib import Path

import psycopg2
import pyarrow as pa
import pyarrow.parquet as pq

log = logging.getLogger("import_table")

# ORDER BY makes the row order fixed, so a rerun writes the same file.
# orders is cut off at the batch date, so newer orders do not change an old batch.
TABLES = {
    "customers": ("SELECT customer_id, name, city FROM customers ORDER BY customer_id",
                  pa.schema([("customer_id", pa.int32()), ("name", pa.string()), ("city", pa.string())])),
    "products": ("SELECT product_id, category, price FROM products ORDER BY product_id",
                 pa.schema([("product_id", pa.int32()), ("category", pa.string()),
                            ("price", pa.decimal128(10, 2))])),
    "orders": ("SELECT order_id, customer_id, product_id, quantity, order_date FROM orders "
               "WHERE order_date <= %(batch_date)s ORDER BY order_id",
               pa.schema([("order_id", pa.int32()), ("customer_id", pa.int32()),
                          ("product_id", pa.int32()), ("quantity", pa.int32()),
                          ("order_date", pa.date32())])),
}


def fetch(table, batch_date):
    """Read the table from the source database as an Arrow table."""
    query, schema = TABLES[table]
    conn = psycopg2.connect("")  # PG* environment variables
    try:
        with conn.cursor() as cur:
            cur.execute(query, {"batch_date": batch_date})
            rows = cur.fetchall()
    finally:
        conn.close()
    if not rows:
        raise ValueError(f"{table}: no rows for batch date {batch_date}")
    columns = [pa.array(col, type=field.type) for col, field in zip(zip(*rows), schema)]
    return pa.Table.from_arrays(columns, schema=schema)


def write_atomic(table_data, target_dir):
    """Write to a temp file, then rename, so readers never see a half-written file."""
    target_dir.mkdir(parents=True, exist_ok=True)
    tmp = target_dir / ".data.parquet.tmp"
    pq.write_table(table_data, tmp)
    os.replace(tmp, target_dir / "data.parquet")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", required=True, choices=TABLES)
    parser.add_argument("--batch-date", required=True, type=date.fromisoformat)
    parser.add_argument("--data-dir", required=True, type=Path)
    args = parser.parse_args()

    data = fetch(args.table, args.batch_date)
    target = args.data_dir / "raw" / args.batch_date.isoformat() / args.table
    write_atomic(data, target)
    log.info("imported %d rows of %s into %s", data.num_rows, args.table, target)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        main()
    except Exception:
        log.exception("import failed")
        sys.exit(1)
