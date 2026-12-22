FROM apache/airflow:slim-3.4.1-python3.12

# Spark needs Java.
USER root
RUN apt-get update \
  && apt-get install -y --no-install-recommends default-jre-headless \
  && rm -rf /var/lib/apt/lists/*

# Our own packages live in a separate environment, away from Airflow's.
# Optional: put a PySpark .whl file in airflow/wheels to skip that big download.
COPY requirements.txt wheels /tmp/wheels/
RUN --mount=type=cache,target=/root/.cache/pip \
  python -m venv /opt/pipeline \
  && /opt/pipeline/bin/pip install --timeout 120 --retries 10 \
    --find-links /tmp/wheels -r /tmp/wheels/requirements.txt
# A PySpark package built on Windows loses the "may run" permission. Put it back.
RUN chmod -R a+rx /opt/pipeline/lib/python3.12/site-packages/pyspark/bin
USER airflow
