"""Look at one hour of GH Archive data. This only reads and prints; it saves nothing."""

from pathlib import Path

from pyspark.sql import functions as F

from spark_session import get_spark

INPUT = Path(__file__).resolve().parent.parent / "data" / "sample" / "2025-09-10-15.json.gz"

# List only the fields we need. Spark then skips the rest, which saves memory.
SCHEMA = """
    id STRING,
    type STRING,
    created_at TIMESTAMP,
    actor STRUCT<login: STRING>,
    repo STRUCT<name: STRING>,
    payload STRUCT<
        action: STRING,
        pull_request: STRUCT<base: STRUCT<repo: STRUCT<id: BIGINT, language: STRING>>>
    >
"""

spark = get_spark("explore")

try:
    base_repo = F.col("payload.pull_request.base.repo")
    events = (
        spark.read.schema(SCHEMA)
        .json(str(INPUT))
        .select(
            "id",
            "type",
            "created_at",
            F.col("actor.login").alias("user"),
            F.col("repo.name").alias("repo"),
            F.col("payload.action").alias("action"),
            base_repo["id"].alias("base_repo_id"),
            base_repo["language"].alias("language"),
        )
        .cache()  # keep this small table, so the big file is read only once
    )

    print("\n=== Total number of events ===")
    print(f"{events.count():,}")

    print("\n=== Events of each type ===")
    events.groupBy("type").count().orderBy(F.desc("count")).show(50, truncate=False)

    print("=== A few sample rows ===")
    events.select("id", "type", "user", "repo", "created_at").show(5, truncate=40)

    # Each row is one event, so the same pull request can appear more than once.
    pull_requests = events.where(F.col("type") == "PullRequestEvent")
    no_language = F.col("language").isNull() | (F.trim("language") == "")
    summary = pull_requests.agg(
        F.count("*").alias("total"),
        F.count("base_repo_id").alias("with_repo_details"),
        F.count(F.when(no_language, 1)).alias("no_language"),
    ).first()

    print("=== Programming language in pull request events ===")
    print(f"Pull request events:       {summary['total']:,}")
    print(f"With repo details:         {summary['with_repo_details']:,}")
    print(f"With a language:           {summary['total'] - summary['no_language']:,}")
    if summary["total"]:
        share = summary["no_language"] / summary["total"]
        print(f"With no language:          {summary['no_language']:,} ({share:.1%})")

    print("\n=== Top 10 languages (pull request events) ===")
    (
        pull_requests.where(~no_language)
        .groupBy("language")
        .count()
        .orderBy(F.desc("count"), "language")
        .show(10, truncate=False)
    )
finally:
    spark.stop()
