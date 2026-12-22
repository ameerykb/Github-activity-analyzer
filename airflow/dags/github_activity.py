"""Download -> clean -> analyze -> load, as one Airflow workflow."""

from datetime import timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PYTHON = "/opt/pipeline/bin/python"

with DAG(
    dag_id="github_activity",
    description="Build the GitHub activity summary tables",
    schedule=None,  # the sample is fixed, so start it by hand
    catchup=False,
    max_active_runs=1,  # two runs at once would write the same files
    default_args={"retries": 1, "retry_delay": timedelta(minutes=1)},
):
    steps = [
        BashOperator(
            task_id=name,
            bash_command=f"{PYTHON} /opt/project/{script}",
            execution_timeout=timedelta(hours=1),
        )
        for name, script in (
            ("download", "spark/download.py"),
            ("clean", "spark/clean.py"),
            ("analyze", "spark/analyze.py"),
            ("load", "database/load.py"),
        )
    ]
    for before, after in zip(steps, steps[1:]):
        before >> after
