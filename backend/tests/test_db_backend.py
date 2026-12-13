import re
from collections import OrderedDict
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.config import Settings
from app.db import Database
from app.db_backend import (
    CompatRow,
    DatabaseConnectionError,
    PostgresBackend,
    PostgresConnection,
    begin_db_metrics,
    end_db_metrics,
    translate_postgres_sql,
)
from app.schemas import Language


def test_translates_placeholders_and_json_extract():
    sql = "DELETE FROM t WHERE session_id = ? AND json_extract(citation_json, '$.document_id') = ?"
    translated = translate_postgres_sql(sql)
    assert translated == (
        "DELETE FROM t WHERE session_id = %s AND (citation_json::jsonb ->> 'document_id') = %s"
    )


def test_compat_row_supports_name_and_position():
    row = CompatRow(OrderedDict([("name", "sessions"), ("count", 3)]))
    assert row["name"] == "sessions"
    assert row[0] == "sessions"
    assert row[1] == 3
    assert list(row) == ["sessions", 3]
    assert dict(row) == {"name": "sessions", "count": 3}
    assert row.get("missing", "fallback") == "fallback"


def test_postgres_backend_rejects_non_postgres_url():
    with pytest.raises(DatabaseConnectionError):
        PostgresBackend("sqlite:///local.db")


def test_db_metrics_count_queries_without_exposing_sql():
    class _StubCursor:
        description = None
        rowcount = 0

    class _StubConnection:
        def execute(self, sql, params=None):
            return _StubCursor()

    token = begin_db_metrics()
    conn = PostgresConnection(_StubConnection())
    conn.execute("SELECT 1")
    conn.execute("SELECT 2")
    metrics = end_db_metrics(token)

    assert metrics["queries"] == 2
    assert metrics["db_ms"] >= 0
    assert metrics["pool_ms"] == 0
    # The counter only holds numbers, never SQL text or parameters.
    assert set(metrics) == {"queries", "db_ms", "pool_ms"}


def test_no_untyped_is_null_predicate_in_sql():
    # PostgreSQL cannot infer the type of a parameter used only in "? IS NULL".
    # This exact pattern caused the production dashboard 500.
    source = (Path(__file__).resolve().parents[1] / "app" / "db.py").read_text(encoding="utf-8")
    assert not re.search(r"\?\s+IS\s+NULL", source, re.IGNORECASE)


def test_dashboard_overview_owner_and_global_paths(tmp_path):
    db = Database(db_path=str(tmp_path / "dashboard.db"))
    owner_a = db.create_session("Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner-a")
    owner_b = db.create_session("History", "Industrial Revolution", "unspecified", Language.EN, owner_id="owner-b")
    now = datetime.now(UTC).isoformat()
    with db.connect() as conn:
        for session, concept, score in ((owner_a, "chlorophyll", 40), (owner_b, "steam-power", 55)):
            conn.execute(
                """
                INSERT INTO concept_mastery (
                    session_id, concept_tag, mastery_score, attempts_count, updated_at
                ) VALUES (?, ?, ?, 1, ?)
                """,
                (session.id, concept, score, now),
            )

    scoped = db.get_dashboard_overview(owner_id="owner-a")
    assert scoped["total_sessions"] == 1
    assert [item["concept_tag"] for item in scoped["top_concepts"]] == ["chlorophyll"]

    everything = db.get_dashboard_overview(owner_id=None)
    assert everything["total_sessions"] == 2
    assert {item["concept_tag"] for item in everything["top_concepts"]} == {"chlorophyll", "steam-power"}


def test_settings_validate_database_and_supabase_configuration():
    bad_database = Settings(
        database_url="sqlite:///local.db",
        allowed_origins="http://localhost:5173",
    )
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        bad_database.validate_security()

    partial_supabase = Settings(
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="",
        allowed_origins="http://localhost:5173",
    )
    with pytest.raises(RuntimeError, match="SUPABASE_SERVICE_ROLE_KEY"):
        partial_supabase.validate_security()

    missing_production_database = Settings(
        environment="production",
        allowed_origins="http://localhost:5173",
        gemini_api_key="configured",
    )
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        missing_production_database.validate_security()
