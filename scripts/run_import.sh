#!/usr/bin/env bash
# Usage: run_import.sh <table> <batch_date>
source "$(dirname "$0")/common.sh"

main() {
    [[ $# -eq 2 ]] || { log "usage: $0 <table> <batch_date>"; exit 2; }
    load_env
    activate_venv
    log "import start table=$1 batch_date=$2"
    python "$PROJECT_DIR/jobs/import_table.py" --table "$1" --batch-date "$2" --data-dir "$DATA_DIR"
    log "import done table=$1"
}

main "$@"
