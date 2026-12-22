"""Small check that Spark works on this laptop and can save a Parquet file."""

from pathlib import Path

from spark_session import get_spark

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "spark_test"

spark = get_spark("spark-test")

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
