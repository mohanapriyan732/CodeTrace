"""Small database compatibility layer.

The application was written against the sqlite3 DB-API. This module keeps
SQLite for local development/tests and adapts PostgreSQL (Supabase) to the same
surface: execute/executescript, positional parameters, dict-like rows and
transaction context. It deliberately contains no application business logic.
"""

from __future__ import annotations

import contextvars
import re
import sqlite3
import threading
import time
from collections import OrderedDict
from typing import Any, Iterable

try:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool
except ImportError:  # pragma: no cover - exercised only when the optional driver is absent
    psycopg = None
    dict_row = None
    ConnectionPool = None


class DatabaseConnectionError(RuntimeError):
    """Raised with a safe message when the configured database cannot be reached."""


class CompatRow:
    """Row supporting both sqlite3-style name access and positional access."""

    __slots__ = ("_mapping", "_values")

    def __init__(self, mapping: dict[str, Any] | OrderedDict[str, Any]) -> None:
        self._mapping = OrderedDict(mapping)
        self._values = list(self._mapping.values())

    def __getitem__(self, key: int | str) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return self._mapping[key]

    def __iter__(self):
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def keys(self):
        return self._mapping.keys()

    def get(self, key: str, default: Any = None) -> Any:
        return self._mapping.get(key, default)

    def items(self):
        return self._mapping.items()

    def __repr__(self) -> str:
        return f"CompatRow({dict(self._mapping)!r})"


class NoopCursor:
    def fetchone(self):
        return None

    def fetchall(self):
        return []

    def __iter__(self):
        return iter(())

    rowcount = 0


class PostgresCursor:
    def __init__(self, cursor, columns: list[str]) -> None:
        self._cursor = cursor
        self._columns = columns

    def _wrap(self, row):
        if row is None:
            return None
        if isinstance(row, CompatRow):
            return row
        if isinstance(row, dict):
            return CompatRow(OrderedDict((col, row[col]) for col in self._columns if col in row))
        return CompatRow(OrderedDict(zip(self._columns, row)))

    def fetchone(self):
        return self._wrap(self._cursor.fetchone())

    def fetchall(self):
        return [self._wrap(row) for row in self._cursor.fetchall()]

    def __iter__(self):
        for row in self._cursor:
            yield self._wrap(row)

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    def close(self) -> None:
        self._cursor.close()


_PRAGMA_TABLE_INFO = re.compile(r"^\s*PRAGMA\s+table_info\(([A-Za-z0-9_]+)\)", re.IGNORECASE)
_JSON_EXTRACT = re.compile(r"json_extract\(\s*([A-Za-z0-9_.]+)\s*,\s*'\$\.([A-Za-z0-9_]+)'\s*\)", re.IGNORECASE)

# Per-request database metrics. ContextVars are copied into the threadpool that
# runs sync route handlers, so the dict created by the HTTP middleware is shared
# with the database calls made for that request.
_db_metrics: contextvars.ContextVar[dict[str, float] | None] = contextvars.ContextVar(
    "db_metrics", default=None
)


def begin_db_metrics() -> contextvars.Token:
    """Start collecting sanitized database timings for the current context."""
    return _db_metrics.set({"queries": 0.0, "db_ms": 0.0, "pool_ms": 0.0})


def end_db_metrics(token: contextvars.Token) -> dict[str, float]:
    """Stop collecting and return the counters; safe even if no query ran."""
    metrics = _db_metrics.get() or {"queries": 0.0, "db_ms": 0.0, "pool_ms": 0.0}
    _db_metrics.reset(token)
    return metrics


def _record_query(elapsed_ms: float) -> None:
    metrics = _db_metrics.get()
    if metrics is not None:
        metrics["queries"] += 1
        metrics["db_ms"] += elapsed_ms


def _record_pool_wait(elapsed_ms: float) -> None:
    metrics = _db_metrics.get()
    if metrics is not None:
        metrics["pool_ms"] += elapsed_ms


def translate_postgres_sql(sql: str) -> str:
    """Translate the small SQLite dialect surface used by this backend."""
    translated = _JSON_EXTRACT.sub(lambda m: f"({m.group(1)}::jsonb ->> '{m.group(2)}')", sql)
    # The codebase has no literal question marks in SQL strings; every ? is a placeholder.
    return translated.replace("?", "%s")


class PostgresConnection:
    def __init__(self, connection) -> None:
        self._connection = connection

    def execute(self, sql: str, params: Iterable[Any] = ()) -> PostgresCursor | NoopCursor:
        pragma = _PRAGMA_TABLE_INFO.match(sql)
        if pragma:
            started = time.perf_counter()
            try:
                cursor = self._connection.execute(
                    """
                    SELECT column_name AS name
                    FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (pragma.group(1),),
                )
            finally:
                _record_query((time.perf_counter() - started) * 1000)
            columns = [d.name for d in cursor.description]
            return PostgresCursor(cursor, columns)

        if sql.strip().upper().startswith("PRAGMA "):
            return NoopCursor()

        started = time.perf_counter()
        try:
            cursor = self._connection.execute(
                translate_postgres_sql(sql), tuple(params) if params else None
            )
        finally:
            _record_query((time.perf_counter() - started) * 1000)
        columns = [d.name for d in cursor.description] if cursor.description else []
        return PostgresCursor(cursor, columns)

    def executescript(self, script: str) -> None:
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()


class PostgresBackend:
    def __init__(self, database_url: str, max_pool_size: int = 5, timeout_seconds: int = 10) -> None:
        if psycopg is None or ConnectionPool is None:
            raise DatabaseConnectionError(
                "DATABASE_URL is configured but psycopg is not installed. Install backend requirements."
            )
        if not database_url.lower().startswith(("postgres://", "postgresql://")):
            raise DatabaseConnectionError("DATABASE_URL must be a PostgreSQL connection string.")
        self.database_url = database_url
        self.max_pool_size = max_pool_size
        self.timeout_seconds = timeout_seconds
        self._pool = None
        self._lock = threading.Lock()

    def _get_pool(self):
        with self._lock:
            if self._pool is None:
                try:
                    pool = ConnectionPool(
                        conninfo=self.database_url,
                        min_size=0,
                        max_size=self.max_pool_size,
                        timeout=self.timeout_seconds,
                        open=False,
                        kwargs={
                            # Safe with Supabase's transaction pooler (pgbouncer).
                            "prepare_threshold": None,
                            "row_factory": dict_row,
                            "connect_timeout": self.timeout_seconds,
                        },
                    )
                    pool.open()
                    self._pool = pool
                except Exception as exc:  # noqa: BLE001 - sanitise driver details
                    raise DatabaseConnectionError(
                        "Could not connect to the configured PostgreSQL database. Check DATABASE_URL and network access."
                    ) from exc
            return self._pool

    def connection(self):
        backend = self

        class _Context:
            def __enter__(self_inner):
                pool_started = time.perf_counter()
                try:
                    self_inner._ctx = backend._get_pool().connection()
                    raw = self_inner._ctx.__enter__()
                except DatabaseConnectionError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    raise DatabaseConnectionError(
                        "Could not acquire a PostgreSQL connection. The database may be unavailable."
                    ) from exc
                finally:
                    _record_pool_wait((time.perf_counter() - pool_started) * 1000)
                self_inner.conn = PostgresConnection(raw)
                return self_inner.conn

            def __exit__(self_inner, exc_type, exc, tb):
                try:
                    return self_inner._ctx.__exit__(exc_type, exc, tb)
                finally:
                    del self_inner._ctx

        return _Context()

    def health(self) -> bool:
        try:
            with self.connection() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except DatabaseConnectionError:
            return False
        except Exception:  # noqa: BLE001
            return False

    def close(self) -> None:
        with self._lock:
            if self._pool is not None:
                self._pool.close()
                self._pool = None


class SqliteBackend:
    def __init__(self, path: str) -> None:
        self.path = path

    def connection(self):
        return sqlite3.connect(self.path, check_same_thread=False)
