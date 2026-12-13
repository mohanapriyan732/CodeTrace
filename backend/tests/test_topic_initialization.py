"""Regression tests for reliable PDF/topic initialization.

Root cause: the upload path used to commit the document + chunks first and
extract/persist topics afterwards, in a separate transaction. A failure or
timeout between the two left a document without a topic map, and the UI only
offered a manual Refresh.
"""

import time

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.db import Database
from app.deps import get_db, get_rag_service, get_storage_service, get_topic_service
from app.main import create_app
from app.schemas import LLMTopicExtractionOutput, LLMTopicItem
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService
from app.services.security import rate_limiter
from app.services.storage_service import LocalStorage
from app.services.topic_service import TopicExtractionService

MATERIAL_PAGES = [
    "Photosynthesis converts light energy into chemical energy. Chlorophyll absorbs red and blue light in the chloroplast. "
    "The light-dependent reactions split water and release oxygen, producing ATP and NADPH.",
    "The Calvin cycle fixes carbon dioxide into glucose using RuBisCO in the stroma. The overall equation is "
    "6CO2 + 6H2O + light -> C6H12O6 + 6O2. The rate is limited by light intensity, CO2 concentration and temperature.",
    "Cellular respiration releases energy from glucose. Glycolysis yields pyruvate and ATP in the cytoplasm. "
    "The Krebs cycle produces NADH and FADH0 and oxidative phosphorylation uses oxygen as a final electron acceptor.",
]

MATERIAL_TEXT = (
    "Photosynthesis converts light energy into chemical energy. Chlorophyll absorbs red and blue light. "
    "The Calvin cycle fixes carbon dioxide into glucose. Cellular respiration releases energy from glucose."
)

TOPIC_OUTPUT = LLMTopicExtractionOutput(
    document_title="Biology notes",
    subject="Biology",
    topics=[
        LLMTopicItem(
            title="Photosynthesis",
            summary="Light reactions and the Calvin cycle.",
            concepts=["Chlorophyll", "RuBisCO"],
            page_start=1,
            page_end=3,
            confidence="high",
        )
    ],
)


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    # These tests intentionally upload several PDFs; the global in-process
    # limiter must not interfere.
    rate_limiter._hits.clear()
    yield
    rate_limiter._hits.clear()


def _pdf_bytes(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_textbox((72, 72, 540, 740), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


class FakeTopicAI:
    """Scripted topic extractor. Raise RuntimeError to simulate a hard failure."""

    def __init__(self, output=None, delay: float = 0.0, fail_times: int = 0):
        self.output = output or TOPIC_OUTPUT
        self.delay = delay
        self.fail_times = fail_times
        self.calls = 0

    def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
        if response_schema is not LLMTopicExtractionOutput:
            raise AssertionError(f"Unexpected schema {response_schema}")
        self.calls += 1
        if self.delay:
            time.sleep(self.delay)
        if self.fail_times > 0:
            self.fail_times -= 1
            raise RuntimeError("transient topic extraction failure")
        return self.output


def _make_app(db: Database, topic_ai: FakeTopicAI, tmp_path):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_rag_service] = lambda: RAGService(gemini_client=GeminiClient(api_key=""))
    app.dependency_overrides[get_storage_service] = lambda: LocalStorage(str(tmp_path / "uploads"))
    app.dependency_overrides[get_topic_service] = lambda: TopicExtractionService(gemini_client=topic_ai)
    return app


def _new_session(client: TestClient) -> str:
    response = client.post(
        "/api/sessions",
        json={"subject": "Biology", "assignment": "Photosynthesis", "programming_language": "unspecified", "feedback_language": "en"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _upload_pdf(client: TestClient, session_id: str) -> dict:
    response = client.post(
        f"/api/sessions/{session_id}/documents",
        files={"file": ("biology.pdf", _pdf_bytes(MATERIAL_PAGES), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _persist_material_without_topics(db: Database, session_id: str) -> None:
    """Simulate a legacy/crashed material that has chunks but no topics."""
    rag = RAGService(gemini_client=GeminiClient(api_key=""))
    doc_id, pages, chunks, embeddings, provider = rag.process_text("biology.txt", MATERIAL_TEXT)
    db.save_document_and_chunks(
        document_id=doc_id,
        session_id=session_id,
        filename="biology.txt",
        page_count=len(pages),
        chunks=chunks,
        embeddings=embeddings,
        embedding_provider=provider,
        source_type="text",
        storage_key=None,
        content_type=None,
        size_bytes=None,
    )


def test_upload_persists_document_and_topics_together(tmp_path):
    db = Database(db_path=str(tmp_path / "t.db"))
    client = TestClient(_make_app(db, FakeTopicAI(output=TOPIC_OUTPUT), tmp_path))
    sid = _new_session(client)

    body = _upload_pdf(client, sid)

    assert body["topic_count"] >= 1
    topics = client.get(f"/api/sessions/{sid}/study/topics").json()
    assert topics["topic_status"] == "ready"
    assert topics["topics"], "upload must create a visible topic map"
    assert [d["id"] for d in topics["documents"]] == [body["document_id"]]
    assert len(db.list_topics(sid)) == len(topics["topics"])


def test_failing_topic_extraction_leaves_no_document_or_topics(tmp_path):
    db = Database(db_path=str(tmp_path / "t.db"))
    client = TestClient(_make_app(db, FakeTopicAI(output=TOPIC_OUTPUT, fail_times=1), tmp_path))
    sid = _new_session(client)

    response = client.post(
        f"/api/sessions/{sid}/documents",
        files={"file": ("biology.pdf", _pdf_bytes(MATERIAL_PAGES), "application/pdf")},
    )
    assert response.status_code == 502, response.text

    # Nothing may be committed: a document without topics was the bug.
    assert db.list_documents(sid) == []
    assert db.list_topics(sid) == []


def test_refresh_recovers_material_without_topics(tmp_path):
    db = Database(db_path=str(tmp_path / "t.db"))
    client = TestClient(_make_app(db, FakeTopicAI(output=TOPIC_OUTPUT), tmp_path))
    sid = _new_session(client)
    _persist_material_without_topics(db, sid)

    listed = client.get(f"/api/sessions/{sid}/study/topics").json()
    assert listed["topic_status"] == "missing"
    assert listed["topics"] == []

    refreshed = client.post(f"/api/sessions/{sid}/study/topics/refresh")
    assert refreshed.status_code == 200, refreshed.text
    body = refreshed.json()
    assert body["topic_status"] == "ready"
    assert body["topics"], "refresh must rebuild the topic map from stored chunks"
    assert len(db.list_topics(sid)) == len(body["topics"])


def test_refresh_force_is_idempotent_and_does_not_duplicate_topics(tmp_path):
    db = Database(db_path=str(tmp_path / "t.db"))
    client = TestClient(_make_app(db, FakeTopicAI(output=TOPIC_OUTPUT), tmp_path))
    sid = _new_session(client)
    _upload_pdf(client, sid)

    first = client.post(f"/api/sessions/{sid}/study/topics/refresh?force=true").json()
    second = client.post(f"/api/sessions/{sid}/study/topics/refresh?force=true").json()
    # A recovery call (without force) must not re-extract an existing map.
    recovered = client.post(f"/api/sessions/{sid}/study/topics/refresh").json()

    assert [t["title"] for t in second["topics"]] == [t["title"] for t in first["topics"]]
    assert len({t["title"] for t in second["topics"]}) == len(second["topics"])
    # topic ids change on re-extraction, but the map is identical otherwise
    strip_ids = lambda topics: [{k: v for k, v in t.items() if k != "topic_id"} for t in topics]
    assert strip_ids(second["topics"]) == strip_ids(first["topics"])
    assert strip_ids(second["topics"]) == strip_ids(recovered["topics"])
    assert len(db.list_topics(sid)) == len(second["topics"])


def test_flaky_topic_extraction_recovers_on_retry(tmp_path):
    db = Database(db_path=str(tmp_path / "t.db"))
    client = TestClient(_make_app(db, FakeTopicAI(output=TOPIC_OUTPUT), tmp_path))
    sid = _new_session(client)
    _persist_material_without_topics(db, sid)

    # Flip the fake to fail once (same owner cookie as the first client).
    flaky = FakeTopicAI(output=TOPIC_OUTPUT, fail_times=1)
    client = TestClient(_make_app(db, flaky, tmp_path), cookies=client.cookies)

    failed = client.post(f"/api/sessions/{sid}/study/topics/refresh")
    assert failed.status_code == 502, failed.text
    assert db.list_topics(sid) == []

    ok = client.post(f"/api/sessions/{sid}/study/topics/refresh")
    assert ok.status_code == 200, ok.text
    assert ok.json()["topics"], "retry must recover the topic map"


def test_delayed_topic_extraction_is_waited_for(tmp_path):
    db = Database(db_path=str(tmp_path / "t.db"))
    client = TestClient(_make_app(db, FakeTopicAI(output=TOPIC_OUTPUT, delay=0.2), tmp_path))
    sid = _new_session(client)

    start = time.monotonic()
    body = _upload_pdf(client, sid)
    elapsed = time.monotonic() - start

    assert body["topic_count"] >= 1
    assert elapsed >= 0.1, "upload must not return before topic extraction completes"
