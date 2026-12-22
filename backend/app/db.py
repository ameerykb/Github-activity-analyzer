"""The connection to PostgreSQL. Settings come from .env or the environment."""

import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv(find_dotenv())  # does not replace variables that are already set


def conninfo():
    return make_conninfo(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=os.environ.get("POSTGRES_PORT", "5433"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        options=os.environ.get("POSTGRES_OPTIONS", ""),
        connect_timeout=5,
    )


def create_pool():
    return ConnectionPool(
        conninfo(),
        min_size=1,
        max_size=5,
        timeout=5,
        open=False,
        kwargs={"row_factory": dict_row},
        check=ConnectionPool.check_connection,  # replace connections that were lost
    )
