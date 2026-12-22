"""A small read-only API for the summary tables."""

from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal

import psycopg
from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .db import create_pool


@asynccontextmanager
async def lifespan(app):
    app.state.pool = create_pool()
    app.state.pool.open()
    yield
    app.state.pool.close()


app = FastAPI(title="GitHub Activity Analyzer", lifespan=lifespan)


def get_query(request: Request):
    """Gives each endpoint a simple function: query(sql, params) -> list of rows."""

    def query(sql, params=None):
        with request.app.state.pool.connection() as connection:
            return connection.execute(sql, params).fetchall()

    return query


Db = Annotated[object, Depends(get_query)]
IncludeBots = Annotated[bool, Query(description="false = people only")]
Limit = Annotated[int, Query(ge=1, le=20)]


@app.exception_handler(psycopg.OperationalError)
def database_down(request, error):
    return JSONResponse({"detail": "The database is not available."}, status_code=503)


@app.exception_handler(psycopg.errors.UndefinedTable)
def not_loaded(request, error):
    return JSONResponse({"detail": "The data is not loaded yet."}, status_code=503)


class Overview(BaseModel):
    events: int
    opened_prs: int
    bot_events_share_pct: float
    first_month: date
    last_month: date


class LanguageMonth(BaseModel):
    month: date
    language: str
    opened_prs: int
    share_pct: float


class LanguageGrowth(BaseModel):
    language: str
    early_prs: int
    late_prs: int
    early_share_pct: float
    late_share_pct: float
    change_points: float
    growth_pct: float
    is_small: bool


class Repo(BaseModel):
    rank: int
    repo_id: int
    repo_name: str
    events: int
    opened_prs: int
    users: int


class EventTypeMonth(BaseModel):
    month: date
    event_type: str
    events: int
    share_pct: float


class ActorMonth(BaseModel):
    month: date
    actor_type: Literal["bot", "human"]
    events: int
    opened_prs: int
    events_share_pct: float
    opened_prs_share_pct: float


@app.get("/api/health")
def health(query: Db):
    query("SELECT 1")
    return {"status": "ok"}


@app.get("/api/overview")
def overview(query: Db) -> Overview | None:
    """Totals for the whole sample. Returns null when no data is loaded."""
    row = query(
        """
        SELECT sum(events) AS events,
               sum(opened_prs) AS opened_prs,
               100.0 * sum(events) FILTER (WHERE actor_type = 'bot') / sum(events)
                   AS bot_events_share_pct,
               min(month) AS first_month,
               max(month) AS last_month
        FROM bots_vs_humans
        """
    )[0]
    if row["events"] is None:
        return None
    row["bot_events_share_pct"] = row["bot_events_share_pct"] or 0
    return row


@app.get("/api/languages/trends")
def language_trends(
    query: Db, include_bots: IncludeBots = True, limit: Limit = 8
) -> list[LanguageMonth]:
    """Monthly share of the languages with the most opened pull requests overall."""
    return query(
        """
        WITH top AS (
            SELECT language FROM language_by_month
            WHERE include_bots = %(bots)s AND language <> 'Unknown'
            GROUP BY language ORDER BY sum(opened_prs) DESC, language LIMIT %(limit)s
        )
        SELECT month, language, opened_prs, share_pct
        FROM language_by_month JOIN top USING (language)
        WHERE include_bots = %(bots)s
        ORDER BY month, opened_prs DESC, language
        """,
        {"bots": include_bots, "limit": limit},
    )


@app.get("/api/languages/growth")
def language_growth(
    query: Db,
    include_bots: IncludeBots = True,
    direction: Literal["up", "down"] = "up",
    limit: Limit = 10,
) -> list[LanguageGrowth]:
    """Languages whose share grew (up) or fell (down) the most, Jan-Mar to Jul-Sep."""
    sign = 1 if direction == "up" else -1
    return query(
        """
        SELECT * FROM language_growth
        WHERE include_bots = %(bots)s AND growth_pct * %(sign)s > 0
        ORDER BY growth_pct * %(sign)s DESC, language LIMIT %(limit)s
        """,
        {"bots": include_bots, "sign": sign, "limit": limit},
    )


@app.get("/api/repos/top")
def top_repos(
    query: Db,
    include_bots: IncludeBots = True,
    ranked_by: Literal["users", "events"] = "users",
    limit: Limit = 10,
) -> list[Repo]:
    """Ranked by different users (stars do not count) or by the number of events."""
    return query(
        """
        SELECT * FROM top_repos
        WHERE include_bots = %s AND ranked_by = %s ORDER BY rank LIMIT %s
        """,
        (include_bots, ranked_by, limit),
    )


@app.get("/api/events/types")
def event_types(query: Db, include_bots: IncludeBots = True) -> list[EventTypeMonth]:
    return query(
        """
        SELECT * FROM event_types_by_month WHERE include_bots = %s
        ORDER BY month, events DESC, event_type
        """,
        (include_bots,),
    )


@app.get("/api/bots-vs-humans")
def bots_vs_humans(query: Db) -> list[ActorMonth]:
    return query("SELECT * FROM bots_vs_humans ORDER BY month, actor_type")
