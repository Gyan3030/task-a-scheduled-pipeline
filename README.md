# Task A: Scheduled data pipeline

Airflow DAG -> shell script -> Python / `spark-submit`.

```
compute_batch_date -> import_customers, import_products, import_orders (max 2 at once) -> spark_summary
Postgres (container) -> data/raw/<date>/<table>/ -> data/result/<date>/
```
## Workflow
```mermaid
flowchart TD
    S["Airflow: daily 02:00 IST"] --> B["compute_batch_date"]
    subgraph IMPORTS["run_import.sh, max 2 at once"]
        C["import_customers"]
        P["import_products"]
        O["import_orders"]
    end
    B --> IMPORTS
    DB[("PostgreSQL in Docker")] -.-> IMPORTS
    IMPORTS --> R[("data/raw/batch_date")]
    R --> K["spark_summary: run_spark.sh, spark-submit"]
    K --> OUT[("data/result/batch_date")]
```

## Requirements
Linux (or WSL2 Ubuntu), Docker, Python 3.12+, Java 17 or 21, `pstree` (`psmisc`), `ss` (`iproute2`).
Airflow 3.x. Run all commands from the project folder.

## 1. Project environment and source database
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # then set PGPASSWORD
docker compose up -d
set -a; source .env; set +a
.venv/bin/python scripts/generate_data.py
```

## 2. Airflow (its own environment, so it does not clash with PySpark)
```bash
python3 -m venv ~/airflow-venv
PY=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
~/airflow-venv/bin/pip install "apache-airflow==3.4.0" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-$PY.txt"

source ~/airflow-venv/bin/activate
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow db migrate
airflow pools set import_pool 2 "limit parallel imports"
airflow standalone              # UI: http://localhost:8080
```
The login password is printed by `standalone` (also stored in `$AIRFLOW_HOME`).

## 3. Run
In the UI, switch `sales_pipeline` on. It runs every day at 02:00 IST for the previous day.
Manual run: Trigger, optionally with `batch_date` and `hold_seconds`. From a terminal
(activate the Airflow venv and export the same variables):
```bash
airflow dags trigger sales_pipeline
airflow dags trigger sales_pipeline --conf '{"batch_date":"YYYY-MM-DD"}'
```
The laptop and `airflow standalone` must be running at 02:00 for the scheduled run to start on time.

## Demonstrations
**Retry:** `docker compose stop`, trigger the DAG, watch the imports go to *up_for_retry*,
then `docker compose start`. The retry (after 1 minute) succeeds.

**Rerun gives the same output:**
```bash
.venv/bin/python scripts/check_output.py data/result/YYYY-MM-DD   # note the sha256
# trigger the same batch_date again, then run the command again: same sha256
```

**Process tree:** trigger with `{"hold_seconds": 300}`, wait until the `spark_summary` log says
"holding", then run `bash scripts/capture_process_tree.sh`. See `docs/process_tree.md`.

## Design decisions
| Point | How |
|---|---|
| Batch date computed once | `compute_batch_date` pushes it to XCom; all tasks read it |
| Retries | 2 retries, 1 minute apart |
| Timeouts | `execution_timeout` on every task |
| Limited imports | pool `import_pool` with 2 slots |
| Rerun safety | files are replaced, never appended; rows are sorted; orders are cut off at the batch date |
| Spark always stops | `spark.stop()` is in a `finally` block |
| Failures | Python scripts exit 1; shell scripts use `set -euo pipefail` |

**Limits of rerun safety:** the rows are identical, but Spark changes the part-file name and some
Parquet footer bytes on each write, so compare data (`check_output.py`), not file bytes.
`customers` and `products` have no history in the source: if they are edited, a rerun of an old
date uses the new values.

## Troubleshooting
- Task stays *scheduled*: the pool was not created (`airflow pools list`).
- `spark-submit` errors about versions: `unset SPARK_HOME` before starting Airflow, so the
  PySpark from `.venv` is used.
- Java error: check `java -version` (17 or 21).

## Results
![All DAG runs](docs/screenshots/run_all.png)
![A single successful run](docs/screenshots/run_single.png)

Labelled process tree: [docs/process_tree.md](docs/process_tree.md)

## Process tree (labelled)
![Labelled process tree](docs/process_tree_labelled.png)
