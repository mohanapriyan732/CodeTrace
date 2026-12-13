from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.db import Database
from app.deps import get_db
from app.main import create_app
from app.schemas import Language
from app.services.review_service import SpacedRepetitionService


def _client(db: Database) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


def _session(client: TestClient) -> str:
    response = client.post(
        "/api/sessions",
        json={
            "subject": "Biology",
            "assignment": "Photosynthesis",
            "programming_language": "unspecified",
            "feedback_language": "en",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_review_identity_reset_and_material_isolation(tmp_path):
    db = Database(db_path=str(tmp_path / "reviews.db"))
    sid = db.create_session(
        "Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner"
    ).id
    service = SpacedRepetitionService(db)

    first = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="chlorophyll",
        topic_id=None,
        topic_title="Chlorophyll",
        material_id="doc-a",
        material_title="biology-a.pdf",
        origin="study",
        last_score=35,
        last_status="MISCONCEPTION",
    )
    again = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="chlorophyll",
        topic_id=None,
        topic_title="Chlorophyll",
        material_id="doc-a",
        material_title="biology-a.pdf",
        origin="study",
        last_score=20,
        last_status="MISCONCEPTION",
    )
    other_material = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="chlorophyll",
        topic_id=None,
        topic_title="Chlorophyll",
        material_id="doc-b",
        material_title="biology-b.pdf",
        origin="study",
        last_score=30,
        last_status="MISCONCEPTION",
    )

    assert first["id"] == again["id"]
    assert again["stage"] == 1
    assert other_material["id"] != first["id"]
    assert len(db.list_spaced_reviews(owner_id="owner")) == 2

    advanced = service.complete_review(
        first["id"], passed=True, score=80, last_status="MASTERED", question_id="q1"
    )
    assert advanced.stage == 2
    reset = service.complete_review(
        first["id"], passed=False, score=25, last_status="MISCONCEPTION", question_id="q2"
    )
    assert reset.action == "reset"
    assert reset.stage == 1
    assert reset.interval_days == 1


def test_reviews_api_due_upcoming_owner_scope_and_fast_forward(tmp_path):
    db = Database(db_path=str(tmp_path / "api-reviews.db"))
    client = _client(db)
    sid = _session(client)
    service = SpacedRepetitionService(db)
    now = datetime.now(UTC)

    due = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="binary-search",
        topic_id=None,
        topic_title="Binary Search",
        material_id="",
        material_title="dsa.pdf",
        origin="study",
        last_score=35,
        last_status="MISCONCEPTION",
        now=now - timedelta(days=2),
    )
    upcoming = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="deadlock",
        topic_id=None,
        topic_title="Deadlocks",
        material_id="",
        material_title="os.pdf",
        origin="viva",
        last_score=45,
        last_status="PARTIAL",
        now=now,
    )

    queue = client.get("/api/reviews")
    assert queue.status_code == 200
    body = queue.json()
    assert [item["id"] for item in body["due"]] == [due["id"]]
    assert [item["id"] for item in body["upcoming"]] == [upcoming["id"]]
    assert body["demo_tools_enabled"] is True

    forwarded = client.post(f"/api/reviews/{upcoming['id']}/fast-forward")
    assert forwarded.status_code == 200
    forwarded_body = forwarded.json()
    assert forwarded_body["stage"] == upcoming["stage"]
    assert forwarded_body["last_score"] == upcoming["last_score"]
    assert forwarded_body["due"] is True

    other_owner = TestClient(client.app)
    assert other_owner.get("/api/reviews").json()["due"] == []
    assert other_owner.post(f"/api/reviews/{upcoming['id']}/fast-forward").status_code == 404


def test_review_with_missing_material_is_flagged(tmp_path):
    db = Database(db_path=str(tmp_path / "orphan.db"))
    sid = db.create_session(
        "History", "Industrial Revolution", "unspecified", Language.EN, owner_id="owner"
    ).id
    SpacedRepetitionService(db).enroll_weak_concept(
        session_id=sid,
        concept_tag="steam-power",
        topic_id=None,
        topic_title="Steam power",
        material_id="deleted-document",
        material_title="history.pdf",
        origin="study",
        last_score=30,
        last_status="MISCONCEPTION",
    )
    item = db.list_spaced_reviews(owner_id="owner")[0]
    assert item.material_available is False
