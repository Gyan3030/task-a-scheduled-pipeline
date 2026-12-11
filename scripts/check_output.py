"""Print a fingerprint of the data in a result folder (ignores file names and metadata)."""
import argparse
import hashlib
import logging
import sys

import pyarrow.parquet as pq

log = logging.getLogger("check_output")


def fingerprint(folder):
    """Hash the rows in sorted order."""
    rows = pq.read_table(folder).to_pylist()
    text = "\n".join(sorted(repr(row) for row in rows))
    return len(rows), hashlib.sha256(text.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    args = parser.parse_args()
    rows, digest = fingerprint(args.folder)
    log.info("rows=%d sha256=%s", rows, digest)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        main()
    except Exception:
        log.exception("check failed")
        sys.exit(1)
