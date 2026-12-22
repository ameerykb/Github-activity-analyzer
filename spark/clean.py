"""Clean the raw GH Archive files and save them as Parquet, split by date.

Every run rebuilds the output from all files in data/raw, so running it
again never duplicates data.
"""

import argparse
from pathlib import Path

from pyspark.sql import functions as F

from spark_session import get_spark

DATA = Path(__file__).resolve().parent.parent / "data"
RAW = DATA / "raw"
CLEAN = DATA / "processed" / "events"

# The fixed list of fields we read. Spark ignores everything else.
SCHEMA = """
    id STRING,
    type STRING,
    created_at TIMESTAMP,
    actor STRUCT<login: STRING>,
    repo STRUCT<id: BIGINT, name: STRING>,
    payload STRUCT<
        action: STRING,
        number: BIGINT,
        pull_request: STRUCT<base: STRUCT<repo: STRUCT<language: STRING>>>
    >
"""


def read_raw(spark, raw_dir):
    return spark.read.schema(SCHEMA).json(str(Path(raw_dir) / "*.json.gz"))


def clean_events(raw):
    """Turn raw events into one simple, flat table."""
    is_pr = F.col("type") == "PullRequestEvent"
    language = F.trim("payload.pull_request.base.repo.language")

    return (
        raw.where("id IS NOT NULL AND type IS NOT NULL AND created_at IS NOT NULL")
        .select(
            F.col("id").alias("event_id"),
            F.col("type").alias("event_type"),
            "created_at",
            F.col("repo.id").alias("repo_id"),
            F.col("repo.name").alias("repo_name"),
            F.col("actor.login").alias("username"),
            # These three are only filled in for pull request events.
            F.when(is_pr, F.col("payload.action")).alias("pr_action"),
            F.when(is_pr, F.col("payload.number")).alias("pr_number"),
            F.when(
                is_pr,
                F.when(language.isNull() | (language == ""), "Unknown").otherwise(language),
            ).alias("pr_language"),
            F.coalesce(F.lower("actor.login").endswith("[bot]"), F.lit(False)).alias("is_bot"),
            F.to_date("created_at").alias("event_date"),
        )
        .dropDuplicates(["event_id"])
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=CLEAN)
    args = parser.parse_args()

    files = sorted(args.raw.glob("*.json.gz"))
    if not files:
        raise SystemExit(f"No .json.gz files found in {args.raw}")
    print(f"Cleaning {len(files)} file(s)...")

    spark = get_spark("clean")
    try:
        (
            clean_events(read_raw(spark, args.raw))
            .repartition("event_date")  # one tidy file per date
            .write.mode("overwrite")  # replace the old output, never add to it
            .partitionBy("event_date")
            .parquet(str(args.out))
        )

        events = spark.read.parquet(str(args.out))
        print(f"Saved {events.count():,} events to {args.out}")
        events.groupBy("event_date").count().orderBy("event_date").show(100)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
