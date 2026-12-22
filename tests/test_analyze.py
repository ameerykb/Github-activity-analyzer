from datetime import date, datetime

import pytest

import analyze

COLUMNS = (
    "event_type string, created_at timestamp, repo_id long, repo_name string, username string, "
    "pr_action string, pr_language string, is_bot boolean, event_date date"
)


def pr(month, language, user="ann", action="opened", bot=False, repo=1, name="a/b"):
    when = datetime(2025, month, 8)
    return ("PullRequestEvent", when, repo, name, user, action, language, bot, when.date())


@pytest.fixture
def make(spark):
    return lambda rows: analyze.add_month(spark.createDataFrame(rows, COLUMNS))


def test_language_share_counts_only_opened_and_respects_bots(make):
    events = make(
        [pr(1, "Go"), pr(1, "Go", action="closed"), pr(1, "Rust", bot=True, user="x[bot]")]
    )
    rows = {(r.include_bots, r.language): r for r in analyze.language_by_month(events).collect()}
    assert rows[(True, "Go")].share_pct == 50
    assert rows[(False, "Go")].share_pct == 100
    assert (False, "Rust") not in rows
    assert rows[(True, "Go")].month == date(2025, 1, 1)


def test_growth_uses_share_not_raw_counts(make):
    # Go doubles in raw count, but so does everything else: its share is flat.
    events = make(
        [pr(1, "Go"), pr(1, "Java")]
        + [pr(8, "Go")] * 2
        + [pr(8, "Java")] * 2
        + [pr(5, "Go")] * 9  # middle months are not part of the comparison
    )
    rows = {r.language: r for r in analyze.language_growth(events, 3).collect() if r.include_bots}
    assert rows["Go"].growth_pct == 0
    assert (rows["Go"].early_prs, rows["Go"].late_prs) == (1, 2)


def test_growth_ignores_small_languages(make):
    events = make([pr(1, "Go")] * 5 + [pr(8, "Go")] * 5 + [pr(1, "Zig"), pr(8, "Zig")])
    assert {r.language for r in analyze.language_growth(events, 5).collect()} == {"Go"}


def test_small_languages_are_marked_by_their_number_of_pull_requests(make):
    events = make([pr(1, "Go")] * 3 + [pr(8, "Go")] * 3 + [pr(1, "Zig")] * 3 + [pr(8, "Zig")] * 2)
    rows = analyze.language_growth(events, min_prs=2, small=6).where("include_bots").collect()
    assert {r.language: r.is_small for r in rows} == {"Go": False, "Zig": True}


def test_renamed_repo_is_counted_once_with_its_newest_name(make):
    events = make([pr(1, "Go", name="old/name"), pr(8, "Go", name="new/name", user="bob")])
    row = analyze.top_repos(events).where("include_bots AND ranked_by = 'users'").collect()
    assert [(r.repo_name, r.events, r.users, r["rank"]) for r in row] == [("new/name", 2, 2, 1)]


def test_repo_rankings_differ_for_scripts_and_ignore_stars(make):
    star = ("WatchEvent", *pr(1, None, user="fan", repo=2, name="team/app")[1:5], None, None, False, date(2025, 1, 8))
    events = make(
        [pr(1, "Go", user="script", repo=1, name="solo/spam")] * 5
        + [pr(1, "Go", user=u, repo=2, name="team/app") for u in ("ann", "bob")]
        + [star]
    )
    first = analyze.top_repos(events).where("rank = 1 AND NOT include_bots").collect()
    assert {r.ranked_by: (r.repo_name, r.users) for r in first} == {
        "events": ("solo/spam", 1),
        "users": ("team/app", 2),
    }


def test_bots_vs_humans(make):
    events = make([pr(1, "Go")] * 3 + [pr(1, "Go", bot=True)])
    rows = {r.actor_type: r for r in analyze.bots_vs_humans(events).collect()}
    assert rows["bot"].events_share_pct == 25
    assert rows["human"].opened_prs == 3


def test_missing_months_stop_the_analysis(make):
    with pytest.raises(SystemExit, match="2025-07, 2025-08, 2025-09"):
        analyze.check_months(make([pr(1, "Go"), pr(2, "Go"), pr(3, "Go")]))


def test_month_without_pull_requests_gives_zero_share(make):
    row = analyze.bots_vs_humans(make([pr(1, "Go", action="closed")])).first()
    assert row.opened_prs_share_pct == 0
