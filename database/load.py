"""Load the summary CSV files into PostgreSQL.

Everything happens in one transaction: the old tables are replaced by the new
ones, or, if anything fails, the old tables stay. So rerunning is always safe.
"""

import csv
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = Path(__file__).resolve().parent / "schema.sql"
SUMMARY = Path(os.environ.get("SUMMARY_DIR", ROOT / "data" / "summary"))
TABLES = (
    "language_by_month",
    "language_growth",
    "top_repos",
    "event_types_by_month",
    "bots_vs_humans",
)


def connect():
    load_dotenv(ROOT / ".env")  # does not replace variables that are already set
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=os.environ.get("POSTGRES_PORT", "5433"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=10,
    )


def load_table(cursor, name, path):
    with open(path, encoding="utf-8", newline="") as f:
        columns = next(csv.reader(f))
    with open(path, encoding="utf-8", newline="") as f:
        copy = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv, HEADER true)").format(
            sql.Identifier(name), sql.SQL(", ").join(map(sql.Identifier, columns))
        )
        with cursor.copy(copy) as out:
            out.write(f.read())
    if cursor.rowcount == 0:
        raise SystemExit(f"Stopped: {path} is empty, so the old data was kept.")
    return cursor.rowcount


def main():
    with connect() as connection, connection.cursor() as cursor:
        # Build the tables fresh each time, so changes in schema.sql always apply.
        cursor.execute(
            sql.SQL("DROP TABLE IF EXISTS {}").format(
                sql.SQL(", ").join(map(sql.Identifier, TABLES))
            )
        )
        cursor.execute(SCHEMA.read_text(encoding="utf-8"))
        for name in TABLES:
            print(f"{name}: {load_table(cursor, name, SUMMARY / f'{name}.csv')} rows")
    print("All summary tables are loaded.")


if __name__ == "__main__":
    main()
