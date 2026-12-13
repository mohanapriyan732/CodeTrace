from collections import OrderedDict

import pytest

from app.config import Settings
from app.db_backend import CompatRow, DatabaseConnectionError, PostgresBackend, translate_postgres_sql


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
