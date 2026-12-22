"""These tests use the real PostgreSQL, but in a separate schema that is
removed afterwards. The real tables are never touched."""

import sys
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.db import conninfo  # noqa: E402
from app.main import app  # noqa: E402

SCHEMA = "api_test"
ROWS = """
INSERT INTO language_by_month VALUES
    ('2025-01-01', true, 'Go', 60, 60), ('2025-01-01', true, 'Unknown', 40, 40),
    ('2025-02-01', true, 'Go', 10, 20), ('2025-02-01', true, 'Rust', 40, 80),
    ('2025-01-01', false, 'Rust', 5, 100);
INSERT INTO language_growth VALUES
    (true, 'Go', 60, 10, 60, 20, -40, -66.67, false),
    (true, 'C', 60, 50, 60, 54, -6, -10, false), (true, 'Rust', 5, 40, 5, 80, 75, 1500, true);
INSERT INTO top_repos VALUES (true, 'users', 1, 9, 'a/b', 50, 2, 3),
    (true, 'users', 2, 8, 'c/d', 40, 1, 1), (true, 'events', 1, 7, 'e/f', 900, 0, 1);
INSERT INTO event_types_by_month VALUES ('2025-01-01', true, 'PushEvent', 7, 100);
INSERT INTO bots_vs_humans VALUES
    ('2025-01-01', 'bot', 25, 1, 25, 10), ('2025-01-01', 'human', 75, 9, 75, 90);
"""


@pytest.fixture(scope="module")
def client():
    with pytest.MonkeyPatch.context() as patch:
        with psycopg.connect(conninfo(), autocommit=True) as db:
            db.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
            db.execute(f"CREATE SCHEMA {SCHEMA}")
            db.execute(f"SET search_path TO {SCHEMA}")
            db.execute((BACKEND.parent / "database" / "schema.sql").read_text(encoding="utf-8"))
            db.execute(ROWS)
            patch.setenv("POSTGRES_OPTIONS", f"-c search_path={SCHEMA}")
            with TestClient(app) as test_client:
                yield test_client
            db.execute(f"DROP SCHEMA {SCHEMA} CASCADE")


def get(client, path):
    response = client.get(path)
    assert response.status_code == 200, response.text
    return response.json()


def test_health(client):
    assert get(client, "/api/health") == {"status": "ok"}


def test_overview(client):
    data = get(client, "/api/overview")
    assert (data["events"], data["opened_prs"], data["bot_events_share_pct"]) == (100, 10, 25)


def test_trends_leave_out_unknown_and_respect_limit(client):
    assert {r["language"] for r in get(client, "/api/languages/trends")} == {"Go", "Rust"}
    assert {r["language"] for r in get(client, "/api/languages/trends?limit=1")} == {"Go"}


def test_bot_filter(client):
    rows = get(client, "/api/languages/trends?include_bots=false")
    assert [(r["language"], r["share_pct"]) for r in rows] == [("Rust", 100)]


def test_growth_shows_only_growing_languages(client):
    rows = get(client, "/api/languages/growth")
    assert [(r["language"], r["is_small"]) for r in rows] == [("Rust", True)]


def test_languages_losing_share_start_with_the_biggest_loss(client):
    rows = get(client, "/api/languages/growth?direction=down")
    assert [r["language"] for r in rows] == ["Go", "C"]
    assert client.get("/api/languages/growth?direction=sideways").status_code == 422


def test_repos_and_events(client):
    assert [r["repo_name"] for r in get(client, "/api/repos/top?limit=1")] == ["a/b"]
    assert [r["repo_name"] for r in get(client, "/api/repos/top?ranked_by=events")] == ["e/f"]
    assert get(client, "/api/events/types")[0]["event_type"] == "PushEvent"
    assert len(get(client, "/api/bots-vs-humans")) == 2


def test_bad_limit_is_rejected(client):
    assert client.get("/api/repos/top?limit=0").status_code == 422
    assert client.get("/api/repos/top?limit=999").status_code == 422
