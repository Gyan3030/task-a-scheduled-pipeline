#!/usr/bin/env bash
# Usage: run_spark.sh <batch_date> [hold_seconds]
source "$(dirname "$0")/common.sh"

main() {
    [[ $# -ge 1 ]] || { log "usage: $0 <batch_date> [hold_seconds]"; exit 2; }
    activate_venv
    log "spark job start batch_date=$1"
    spark-submit --master "local[2]" "$PROJECT_DIR/jobs/sales_summary.py" \
        --batch-date "$1" --data-dir "$DATA_DIR" --hold-seconds "${2:-0}"
    log "spark job done"
}

main "$@"
