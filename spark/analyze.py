"""Turn the clean events into small summary tables, saved as CSV files.

Most tables have an include_bots column:
  true  = everyone (people and bots)
  false = people only
"""

import argparse
import csv
from pathlib import Path

from pyspark.sql import Window
from pyspark.sql import functions as F

from spark_session import get_spark

DATA = Path(__file__).resolve().parent.parent / "data"
CLEAN = DATA / "processed" / "events"
SUMMARY = DATA / "summary"

# Growth compares the first three months with the last three months.
# Three months together are steadier than one single day.
EARLY = ("2025-01-01", "2025-03-01")
LATE = ("2025-07-01", "2025-09-01")

# Ignore languages with fewer opened pull requests than this (early + late).
MIN_PULL_REQUESTS = 500
# Mark languages below this as small: with so few, a change of 10% or more may be chance.
SMALL_LANGUAGE = 1000
TOP_REPOS = 20


def add_month(events):
    return events.withColumn("month", F.trunc("event_date", "month"))


def with_bot_filter(events):
    """Give each event a copy for 'everyone', and people a copy for 'people only'."""
    return events.withColumn(
        "include_bots", F.explode(F.array(F.lit(True), F.lit(False)))
    ).where("include_bots OR NOT is_bot")


def share(count, *group):
    """The percentage of the group's total (0 when the group is empty)."""
    total = F.sum(count).over(Window.partitionBy(*group))
    return F.round(F.coalesce(F.try_divide(100 * F.col(count), total), F.lit(0.0)), 4)


def opened_pull_requests(events):
    return events.where("event_type = 'PullRequestEvent' AND pr_action = 'opened'")


def language_by_month(events):
    return (
        with_bot_filter(opened_pull_requests(events))
        .groupBy("month", "include_bots", F.col("pr_language").alias("language"))
        .agg(F.count("*").alias("opened_prs"))
        .withColumn("share_pct", share("opened_prs", "month", "include_bots"))
        .orderBy("month", "include_bots", F.desc("opened_prs"), "language")
    )


def language_growth(events, min_prs=MIN_PULL_REQUESTS, small=SMALL_LANGUAGE):
    period = F.when(F.col("month").between(*EARLY), "early").when(
        F.col("month").between(*LATE), "late"
    )
    counts = (
        with_bot_filter(opened_pull_requests(events))
        .withColumn("period", period)
        .where("period IS NOT NULL")
        .groupBy("include_bots", F.col("pr_language").alias("language"))
        .agg(
            F.count(F.when(F.col("period") == "early", 1)).alias("early_prs"),
            F.count(F.when(F.col("period") == "late", 1)).alias("late_prs"),
        )
    )
    # Work out shares before dropping small languages, so the totals stay right.
    return (
        counts.withColumn("early_share_pct", share("early_prs", "include_bots"))
        .withColumn("late_share_pct", share("late_prs", "include_bots"))
        .where((F.col("early_prs") + F.col("late_prs") >= min_prs) & (F.col("early_prs") > 0))
        .where("language <> 'Unknown'")
        .withColumn("change_points", F.round(F.expr("late_share_pct - early_share_pct"), 4))
        .withColumn(
            "growth_pct", F.round(F.expr("100 * (try_divide(late_share_pct, early_share_pct) - 1)"), 2)
        )
        .withColumn("is_small", F.col("early_prs") + F.col("late_prs") < small)
        .orderBy("include_bots", F.desc("growth_pct"), "language")
    )


def top_repos(events, limit=TOP_REPOS):
    """The most active repos, ranked in two ways.

    events: the most events. Automated scripts with a single user win this one.
    users:  the most different users who did more than give the repo a star.
    """
    is_opened = (F.col("event_type") == "PullRequestEvent") & (F.col("pr_action") == "opened")
    active_user = F.when(F.col("event_type") != "WatchEvent", F.col("username"))
    repos = (
        with_bot_filter(events)
        .groupBy("include_bots", "repo_id")  # by id, because a repo can change its name
        .agg(
            F.max_by("repo_name", "created_at").alias("repo_name"),
            F.count("*").alias("events"),
            F.count(F.when(is_opened, 1)).alias("opened_prs"),
            F.countDistinct(active_user).alias("users"),
        )
        .withColumn("ranked_by", F.explode(F.array(F.lit("events"), F.lit("users"))))
        .withColumn("score", F.expr("if(ranked_by = 'events', events, users)"))
    )
    rank = F.row_number().over(
        Window.partitionBy("include_bots", "ranked_by").orderBy(
            F.desc("score"), F.desc("events"), "repo_id"
        )
    )
    return (
        repos.withColumn("rank", rank)
        .where(F.col("rank") <= limit)
        .select(
            "include_bots", "ranked_by", "rank", "repo_id", "repo_name",
            "events", "opened_prs", "users",
        )
        .orderBy("include_bots", "ranked_by", "rank")
    )


def event_types_by_month(events):
    return (
        with_bot_filter(events)
        .groupBy("month", "include_bots", "event_type")
        .agg(F.count("*").alias("events"))
        .withColumn("share_pct", share("events", "month", "include_bots"))
        .orderBy("month", "include_bots", F.desc("events"), "event_type")
    )


def bots_vs_humans(events):
    is_opened = (F.col("event_type") == "PullRequestEvent") & (F.col("pr_action") == "opened")
    return (
        events.groupBy("month", F.when(F.col("is_bot"), "bot").otherwise("human").alias("actor_type"))
        .agg(F.count("*").alias("events"), F.count(F.when(is_opened, 1)).alias("opened_prs"))
        .withColumn("events_share_pct", share("events", "month"))
        .withColumn("opened_prs_share_pct", share("opened_prs", "month"))
        .orderBy("month", "actor_type")
    )


def check_months(events):
    """Growth needs all six comparison months, or its numbers would be wrong."""
    found = {f"{r.month:%Y-%m}" for r in events.select("month").distinct().collect()}
    needed = {f"2025-{m:02d}" for m in (1, 2, 3, 7, 8, 9)}
    if needed - found:
        raise SystemExit(f"Stopped: no data for {', '.join(sorted(needed - found))}.")


TABLES = {
    "language_by_month": language_by_month,
    "language_growth": language_growth,
    "top_repos": top_repos,
    "event_types_by_month": event_types_by_month,
    "bots_vs_humans": bots_vs_humans,
}


def save_csv(table, path):
    """The tables are tiny, so one plain CSV file each is enough."""
    rows = table.collect()
    part = path.with_suffix(".part")
    with open(part, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(table.columns)
        writer.writerows(rows)
    part.replace(path)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean", type=Path, default=CLEAN)
    parser.add_argument("--out", type=Path, default=SUMMARY)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    spark = get_spark("analyze")
    try:
        events = add_month(spark.read.parquet(str(args.clean)))
        check_months(events)
        for name, build in TABLES.items():
            count = save_csv(build(events), args.out / f"{name}.csv")
            print(f"{name}: {count} rows")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
