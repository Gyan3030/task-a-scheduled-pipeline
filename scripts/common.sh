# Shared setup, sourced by the run_*.sh scripts.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="${DATA_DIR:-$PROJECT_DIR/data}"
VENV_DIR="${VENV_DIR:-$PROJECT_DIR/.venv}"

log() { echo "$(date '+%F %T') [$(basename "$0")] $*"; }

load_env() {
    if [[ ! -f "$PROJECT_DIR/.env" ]]; then
        log "ERROR: $PROJECT_DIR/.env not found (copy .env.example)"
        exit 1
    fi
    set -a
    source "$PROJECT_DIR/.env"
    set +a
}

activate_venv() {
    source "$VENV_DIR/bin/activate"
}
