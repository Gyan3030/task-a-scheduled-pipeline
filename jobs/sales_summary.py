"""Join the imported tables and write sales per city and category for one batch date."""
import argparse
import logging
import sys
import time
from datetime import date
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

log = logging.getLogger("sales_summary")


def summarise(spark, raw_dir):
    """orders + customers + products -> one row per (city, category)."""
    def read(table):
        return spark.read.parquet(str(raw_dir / table))

    return (read("orders")
            .join(read("customers"), "customer_id")
            .join(read("products"), "product_id")
            .groupBy("city", "category")
            .agg(F.count("order_id").alias("order_count"),
                 F.sum("quantity").alias("units"),
                 F.sum(F.col("quantity") * F.col("price")).alias("revenue"))
            .coalesce(1)
            .sortWithinPartitions("city", "category"))


def run(batch_date, data_dir, hold_seconds):
    """Create the session, do the work, and always stop the session."""
    spark = SparkSession.builder.appName(f"sales_summary_{batch_date}").getOrCreate()
    try:
        result = summarise(spark, data_dir / "raw" / batch_date)
        target = data_dir / "result" / batch_date
        # overwrite: rerunning a date replaces the folder instead of adding to it
        result.write.mode("overwrite").parquet(str(target))
        rows = spark.read.parquet(str(target)).count()
        if rows == 0:
            raise ValueError("result is empty")
        log.info("wrote %d rows to %s", rows, target)
        if hold_seconds > 0:
            log.info("holding for %d seconds for process tracing", hold_seconds)
            time.sleep(hold_seconds)
    finally:
        spark.stop()
        log.info("spark session stopped")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-date", required=True, type=date.fromisoformat)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--hold-seconds", type=int, default=0)
    args = parser.parse_args()
    run(args.batch_date.isoformat(), args.data_dir, args.hold_seconds)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        main()
    except Exception:
        log.exception("job failed")
        sys.exit(1)
