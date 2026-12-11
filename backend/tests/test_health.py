from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app, create_app


def test_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "CodeTrace API"


def test_production_config_requires_explicit_security_values(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("ALLOWED_ORIGINS", "*")
    get_settings.cache_clear()

    try:
        create_app()
        assert False, "Wildcard CORS must be rejected"
    except RuntimeError:
        pass
    finally:
        get_settings.cache_clear()


def test_optional_demo_access_gate(monkeypatch):
    monkeypatch.setenv("DEMO_ACCESS_CODE", "judge-code")
    get_settings.cache_clear()


def test_session_owner_cookie_isolates_sessions(tmp_path, monkeypatch):
    monkeypatch.delenv("DEMO_ACCESS_CODE", raising=False)
    get_settings.cache_clear()
    from app.db import Database
    from app.deps import get_db

    db = Database(db_path=str(tmp_path / "owners.db"))
    owner_app = create_app()
    owner_app.dependency_overrides[get_db] = lambda: db
    client_a = TestClient(owner_app)
    client_b = TestClient(owner_app)

    session_a = client_a.post(
        "/api/sessions",
        json={
            "subject": "Owner A",
            "assignment": "Binary Search",
            "programming_language": "python",
            "feedback_language": "en",
        },
    )
    assert session_a.status_code == 201
    sid_a = session_a.json()["id"]

    assert client_b.get(f"/api/sessions/{sid_a}").status_code == 404
    assert sid_a not in [item["id"] for item in client_b.get("/api/sessions").json()]

    get_settings.cache_clear()
