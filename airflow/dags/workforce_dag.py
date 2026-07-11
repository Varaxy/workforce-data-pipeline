"""
workforce_dag.py
Airflow DAG orchestrating the workforce analytics pipeline daily.
Tasks: generate_raw -> load_warehouse -> dbt_build -> export_ml_dataset
Point AIRFLOW__CORE__DAGS_FOLDER at this directory, or copy into your dags/.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
import os

PROJECT_ROOT = os.environ.get(
    "WORKFORCE_PIPELINE_ROOT",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
)
SCRIPTS = os.path.join(PROJECT_ROOT, "scripts")
DBT_DIR = os.path.join(PROJECT_ROOT, "dbt")

default_args = {
    "owner": "varaxy",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="workforce_analytics_pipeline",
    description="Generate, load, transform (dbt), and export workforce shift data",
    default_args=default_args,
    schedule="0 6 * * *",          # daily at 6am
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["workforce", "dbt", "duckdb"],
) as dag:

    generate_raw = BashOperator(
        task_id="generate_raw",
        bash_command=f"python {SCRIPTS}/generate_raw.py",
    )
    load_warehouse = BashOperator(
        task_id="load_warehouse",
        bash_command=f"python {SCRIPTS}/load_warehouse.py",
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {DBT_DIR} && dbt build --no-partial-parse",
    )
    export_ml = BashOperator(
        task_id="export_ml_dataset",
        bash_command=f"python {SCRIPTS}/run_pipeline.py --export-only || python -c \"from scripts.run_pipeline import export_ml; export_ml()\"",
    )

    generate_raw >> load_warehouse >> dbt_build >> export_ml
