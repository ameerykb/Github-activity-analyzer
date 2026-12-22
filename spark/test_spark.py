"""Small check that Spark works on this laptop and can save a Parquet file."""

import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession

# Make Spark use the same Python that runs this script (the one in .venv).
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

# On Windows, Spark needs winutils.exe and hadoop.dll to save files.
# This only affects this script, not the rest of the computer.
if os.name == "nt":
    os.environ["HADOOP_HOME"] = r"C:\hadoop"
    os.environ["PATH"] = r"C:\hadoop\bin" + os.pathsep + os.environ["PATH"]

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "spark_test"

spark = (
    SparkSession.builder.appName("spark-test")
    .master("local[2]")  # use 2 CPU cores
    .config("spark.driver.memory", "1g")  # keep memory low (8GB laptop)
    .config("spark.driver.host", "127.0.0.1")  # stay on this computer
    .config("spark.driver.bindAddress", "127.0.0.1")
    .config("spark.sql.shuffle.partitions", "2")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")

try:
    # Part 1: make a tiny table and count events per type.
    rows = [("alice", "PushEvent"), ("bob", "WatchEvent"), ("alice", "PushEvent")]
    events = spark.createDataFrame(rows, ["user", "event_type"])
    counts = {r["event_type"]: r["count"] for r in events.groupBy("event_type").count().collect()}
    assert counts == {"PushEvent": 2, "WatchEvent": 1}, counts
    print("Part 1 OK: Spark can process data:", counts)

    # Part 2: save the table as Parquet, then read it back.
    events.write.mode("overwrite").parquet(str(OUTPUT))
    saved = sorted(tuple(r) for r in spark.read.parquet(str(OUTPUT)).collect())
    assert saved == sorted(rows), saved
    print("Part 2 OK: Parquet saved and read back from", OUTPUT)
finally:
    spark.stop()
