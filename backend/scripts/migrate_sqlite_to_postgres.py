"""Copy an existing Noevanta SQLite database into PostgreSQL.

The source database is opened read-only and is never modified or deleted.
The default mode is a dry run; pass --apply to write to the target.

Example:
    .\\.venv\\Scripts\\python.exe scripts\\migrate_sqlite_to_postgres.py `
        --source data\\codetrace.db --target-url $env:DATABASE_URL --apply
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import Database

# Parents before children so foreign keys resolve.
TABLE_ORDER = [
    "sessions",
    "documents",
    "document_topics",
    "document_chunks",
    "code_submissions",
    "viva_questions",
    "answer_attempts",
    "concept_mastery",
    "study_questions",
    "study_attempts",
    "spaced_reviews",
]

OWNERSHIP_CHECKS = [
    ("documents", "session_id", "sessions"),
    ("document_topics", "session_id", "sessions"),
    ("document_chunks", "session_id", "sessions"),
    ("viva_questions", "session_id", "sessions"),
    ("answer_attempts", "session_id", "sessions"),
    ("study_questions", "session_id", "sessions"),
    ("study_attempts", "session_id", "sessions"),
    ("spaced_reviews", "session_id", "sessions"),
]


def source_tables(conn: sqlite3.Connection) -> set[str]:
    return {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def source_columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def target_count(target: Database, table: str) -> int:
    with target.connect() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="Path to the existing SQLite database.")
    parser.add_argument("--target-url", default=os.getenv("DATABASE_URL", ""), help="PostgreSQL connection string.")
    parser.add_argument("--apply", action="store_true", help="Actually write rows to the target.")
    args = parser.parse_args()

    source_path = Path(args.source).resolve()
    if not source_path.is_file():
        print(f"Source database not found: {source_path}")
        return 1
    if not args.target_url:
        print("No target URL. Pass --target-url or set DATABASE_URL.")
        return 1
    if not args.target_url.lower().startswith(("postgres://", "postgresql://")):
        print("The target must be a PostgreSQL URL. SQLite is the source only.")
        return 1

    source = sqlite3.connect(f"file:{source_path.as_posix()}?mode=ro", uri=True)
    source.row_factory = sqlite3.Row
    available = source_tables(source)
    tables = [table for table in TABLE_ORDER if table in available]
    unknown = sorted(available - set(TABLE_ORDER) - {"sqlite_sequence"})
    if unknown:
        print(f"Warning: source has unknown tables that will be skipped: {', '.join(unknown)}")

    print(f"Source: {source_path}")
    print(f"Target: PostgreSQL ({'APPLY' if args.apply else 'DRY RUN'})")
    print("Tables:", ", ".join(tables))

    if not args.apply:
        for table in tables:
            count = source.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"[{table}] source rows: {count}")
        source.close()
        print("\nDry run complete. Re-run with --apply to write to PostgreSQL.")
        return 0

    target = Database(database_url=args.target_url)
    failures: list[str] = []

    for table in tables:
        columns = source_columns(source, table)
        source_count = source.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"\n[{table}] source rows: {source_count}")
        if not args.apply:
            continue

        rows = source.execute(f"SELECT * FROM {table}").fetchall()
        placeholders = ", ".join("?" for _ in columns)
        column_list = ", ".join(columns)
        insert_sql = (
            f"INSERT INTO {table} ({column_list}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"
        )
        with target.connect() as conn:
            for row in rows:
                conn.execute(insert_sql, tuple(row[column] for column in columns))
        migrated = target_count(target, table)
        print(f"[{table}] target rows after copy: {migrated}")
        if migrated < source_count:
            failures.append(f"{table}: source {source_count}, target {migrated}")

    if args.apply:
        for table, column, parent in OWNERSHIP_CHECKS:
            if table not in tables:
                continue
            with target.connect() as conn:
                broken = conn.execute(
                    f"""
                    SELECT COUNT(*) FROM {table} child
                    LEFT JOIN {parent} parent ON parent.id = child.{column}
                    WHERE child.{column} IS NOT NULL AND parent.id IS NULL
                    """
                ).fetchone()[0]
            print(f"Ownership check {table}.{column} -> {parent}: {broken} broken")
            if broken:
                failures.append(f"{table}: {broken} rows reference a missing {parent}")

    source.close()
    if failures:
        print("\nMIGRATION VALIDATION FAILED:")
        for failure in failures:
            print(f" - {failure}")
        print("The source SQLite database was not modified.")
        return 1

    print("\nMigration validation passed. The source SQLite database was not modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
