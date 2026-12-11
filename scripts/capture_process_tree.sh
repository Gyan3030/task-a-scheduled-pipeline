#!/usr/bin/env bash
# Run in a second terminal while the Spark job is held. Saves the process tree.
source "$(dirname "$0")/common.sh"

main() {
    local out="$PROJECT_DIR/docs/process_tree_raw.txt"
    local pid
    pid="$(pgrep -f 'java.*SparkSubmit.*sales_summary' | head -n1)" \
        || { log "ERROR: Spark job is not running. Trigger the DAG with hold_seconds=300"; exit 1; }
    {
        echo "# Captured $(date '+%F %T %Z')"
        echo; echo "## pstree: ancestors and children of the Spark driver JVM (pid $pid)"
        pstree -apsT "$pid"
        echo; echo "## ps: pid, parent pid, user, command"
        ps -eo pid,ppid,user,args --forest | grep -E 'airflow|run_spark|spark|pyspark|sales_summary' | grep -v grep
        echo; echo "## localhost TCP connections of the JVM and its Python child (Py4J)"
        if command -v ss >/dev/null; then
            ss -tnp | grep -E "pid=($pid|$(pgrep -P "$pid" | head -n1))," || echo "none found"
        else
            echo "ss not installed (sudo apt install iproute2)"
        fi
    } > "$out"
    log "saved $out"
}

main "$@"
