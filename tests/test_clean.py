import gzip
import json

from clean import clean_events, read_raw


def event(id, type="PushEvent", user="alice", payload=None):
    return {
        "id": id,
        "type": type,
        "created_at": "2025-09-10T15:00:00Z",
        "actor": {"login": user},
        "repo": {"id": 1, "name": "a/b"},
        "payload": payload or {},
    }


def pull_request(language):
    return {
        "action": "opened",
        "number": 7,
        "pull_request": {"base": {"repo": {"language": language}}},
    }


def run(spark, folder, events):
    with gzip.open(folder / "sample.json.gz", "wt", encoding="utf-8") as f:
        for item in events:
            f.write((item if isinstance(item, str) else json.dumps(item)) + "\n")
    return {r["event_id"]: r for r in clean_events(read_raw(spark, folder)).collect()}


def test_duplicates_and_broken_lines_are_removed(spark, tmp_path):
    rows = run(spark, tmp_path, [event("1"), event("1"), event("2"), "{broken"])
    assert sorted(rows) == ["1", "2"]


def test_bots_are_marked(spark, tmp_path):
    rows = run(spark, tmp_path, [event("1", user="dependabot[bot]"), event("2", user="robot")])
    assert rows["1"]["is_bot"] is True
    assert rows["2"]["is_bot"] is False


def test_pull_request_fields(spark, tmp_path):
    rows = run(
        spark,
        tmp_path,
        [
            event("1", "PullRequestEvent", payload=pull_request("Go")),
            event("2", "PullRequestEvent", payload=pull_request(None)),
            event("3", "IssuesEvent", payload={"action": "opened"}),
        ],
    )
    assert (rows["1"]["pr_action"], rows["1"]["pr_number"], rows["1"]["pr_language"]) == ("opened", 7, "Go")
    assert rows["2"]["pr_language"] == "Unknown"
    # Other event types must not get pull request values.
    assert rows["3"]["pr_action"] is None
    assert rows["3"]["pr_language"] is None
