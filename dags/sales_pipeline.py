"""Daily pipeline: compute batch date -> import three tables -> Spark summary."""
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param, task

IST = "Asia/Kolkata"
SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
TABLES = ["customers", "products", "orders"]
BATCH_DATE = "{{ ti.xcom_pull(task_ids='compute_batch_date') }}"

with DAG(
    dag_id="sales_pipeline",
    schedule="0 2 * * *",  # 02:00 every day, in the timezone of start_date (IST)
    start_date=pendulum.datetime(2025, 1, 1, tz=IST),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    params={
        "batch_date": Param(None, type=["null", "string"], description="YYYY-MM-DD. Empty = yesterday (IST)"),
        "hold_seconds": Param(0, type="integer", minimum=0, maximum=600),
    },
) as dag:

    @task(execution_timeout=timedelta(minutes=1))
    def compute_batch_date(**context):
        """Decide the date once. Every later task reads this same value."""
        if context["params"]["batch_date"]:
            return pendulum.parse(context["params"]["batch_date"]).to_date_string()
        run_after = pendulum.instance(context["dag_run"].run_after)
        return run_after.in_timezone(IST).subtract(days=1).to_date_string()

    batch_date = compute_batch_date()

    imports = [
        BashOperator(
            task_id=f"import_{table}",
            bash_command=f"bash '{SCRIPTS}/run_import.sh' {table} {BATCH_DATE}",
            pool="import_pool",  # 2 slots: at most two imports run at once
            execution_timeout=timedelta(minutes=5),
        )
        for table in TABLES
    ]

    summary = BashOperator(
        task_id="spark_summary",
        bash_command=f"bash '{SCRIPTS}/run_spark.sh' {BATCH_DATE} {{{{ params.hold_seconds }}}}",
        execution_timeout=timedelta(minutes=15),
    )

    batch_date >> imports >> summary
