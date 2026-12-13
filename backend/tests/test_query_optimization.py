"""Regression tests for the P0 database round-trip reductions.

These tests run on SQLite. Query counts are measured with SQLite's trace
callback, filtered to real application statements (connection PRAGMAs and
transaction control are ignored).
"""

import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from app.db import Database
from app.schemas import Language

_IGNORED_PREFIXES = ("PRAGMA", "BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE")


@pytest.fixture
def query_counter(monkeypatch):
    statements: list[str] = []
    real_connect = sqlite3.connect

    def counting_connect(*args, **kwargs):
        conn = real_connect(*args, **kwargs)

        def trace(sql):
            text = sql.strip()
            if text and not text.upper().startswith(_IGNORED_PREFIXES):
                statements.append(text)

        conn.set_trace_callback(trace)
        return conn

    monkeypatch.setattr(sqlite3, "connect", counting_connect)
    return statements


def _iso(offset_seconds: int = 0) -> str:
    return (datetime.now(UTC) + timedelta(seconds=offset_seconds)).isoformat()


def _citation(document_id: str = "doc-1") -> str:
    return json.dumps(
        {
            "document_id": document_id,
            "document_name": "notes.pdf",
            "chunk_id": "chunk-1",
            "page_number": 1,
            "quote": "quoted material",
            "verified": True,
        }
    )


def _add_document(db: Database, session_id: str, document_id: str, created_at: str) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO documents (
                id, session_id, filename, page_count, chunk_count, embedding_provider,
                source_type, storage_key, content_type, size_bytes, created_at
            ) VALUES (?, ?, ?, 1, 1, 'test', 'pdf', ?, 'application/pdf', 100, ?)
            """,
            (document_id, session_id, f"{document_id}.pdf", f"key/{document_id}", created_at),
        )


def _add_code(db: Database, session_id: str, code_id: str, code: str, created_at: str) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO code_submissions (id, session_id, language, code, line_count, created_at) VALUES (?, ?, 'python', ?, ?, ?)",
            (code_id, session_id, code, len(code.splitlines()), created_at),
        )


def _add_question(db: Database, session_id: str, code_id: str, question_id: str, created_at: str) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO viva_questions (
                id, session_id, code_id, target_line, target_line_code, concept_tag,
                question, expected_reasoning_json, citation_json, language, created_at
            ) VALUES (?, ?, ?, 1, 'x = 1', 'concept', ?, ?, ?, 'en', ?)
            """,
            (
                question_id,
                session_id,
                code_id,
                f"Question {question_id}?",
                json.dumps(["point"]),
                _citation(),
                created_at,
            ),
        )


def _add_attempt(db: Database, session_id: str, question_id: str, attempt_id: str, created_at: str) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO answer_attempts (
                id, question_id, session_id, student_answer, status, score_delta,
                feedback, reasoning_checks_json, citation_json, created_at
            ) VALUES (?, ?, ?, 'answer', 'PARTIAL', 10, 'feedback', '[]', ?, ?)
            """,
            (attempt_id, question_id, session_id, _citation(), created_at),
        )


def test_get_session_uses_one_query_and_reports_zero_counts(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "single.db"))
    session = db.create_session("Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner-a")

    query_counter.clear()
    fetched = db.get_session(session.id, owner_id="owner-a")

    assert fetched is not None
    assert fetched.document_count == 0
    assert fetched.code_submitted is False
    assert len(query_counter) == 1


def test_get_session_owner_scope_is_preserved(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "owner.db"))
    session = db.create_session("Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner-a")

    query_counter.clear()
    assert db.get_session(session.id, owner_id="owner-b") is None
    assert len(query_counter) == 1


def test_list_sessions_uses_one_query_with_correct_counts(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "list.db"))
    first = db.create_session("Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner-a")
    second = db.create_session("History", "Revolution", "unspecified", Language.EN, owner_id="owner-a")
    _add_document(db, first.id, "doc-a", _iso(-30))
    _add_document(db, first.id, "doc-b", _iso(-20))
    _add_code(db, second.id, "code-a", "print(1)", _iso(-10))

    query_counter.clear()
    sessions = db.list_sessions(owner_id="owner-a")

    assert len(query_counter) == 1
    by_id = {item.id: item for item in sessions}
    assert by_id[first.id].document_count == 2
    assert by_id[first.id].code_submitted is False
    assert by_id[second.id].document_count == 0
    assert by_id[second.id].code_submitted is True
    # Ordering is preserved: newest first.
    assert sessions[0].id == second.id


def test_get_session_detail_preserves_collections_and_latest_code(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "detail.db"))
    session = db.create_session("CS", "Binary Search", "python", Language.EN, owner_id="owner-a")
    _add_document(db, session.id, "doc-old", _iso(-90))
    _add_document(db, session.id, "doc-new", _iso(-60))
    _add_code(db, session.id, "code-old", "old line", _iso(-50))
    _add_code(db, session.id, "code-new", "new line\nsecond line", _iso(-40))
    _add_question(db, session.id, "code-new", "q-old", _iso(-30))
    _add_question(db, session.id, "code-new", "q-new", _iso(-20))
    _add_attempt(db, session.id, "q-old", "attempt-old", _iso(-10))
    _add_attempt(db, session.id, "q-new", "attempt-new", _iso(-5))
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO concept_mastery (
                session_id, concept_tag, mastery_score, attempts_count, updated_at
            ) VALUES (?, 'concept', 42, 2, ?)
            """,
            (session.id, _iso()),
        )

    query_counter.clear()
    detail = db.get_session_detail(session.id, owner_id="owner-a")

    assert detail is not None
    # 8 statements before the optimization; the consolidated path must not exceed 6.
    assert len(query_counter) <= 6
    assert detail.session.document_count == 2
    assert detail.session.code_submitted is True
    assert [doc["id"] for doc in detail.documents] == ["doc-new", "doc-old"]
    assert detail.latest_code is not None
    assert detail.latest_code.code_id == "code-new"
    assert detail.latest_code.numbered_preview == ["1: new line", "2: second line"]
    assert [question.question_id for question in detail.questions] == ["q-new", "q-old"]
    assert [attempt.attempt_id for attempt in detail.attempts] == ["attempt-new", "attempt-old"]
    assert detail.attempts[0].concept_tag == "concept"
    assert len(detail.mastery) == 1
    assert detail.mastery[0].mastery_score == 42


def test_get_session_detail_handles_empty_collections(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "empty_detail.db"))
    session = db.create_session("CS", "Intro", "python", Language.EN, owner_id="owner-a")

    query_counter.clear()
    detail = db.get_session_detail(session.id, owner_id="owner-a")

    assert detail is not None
    assert detail.documents == []
    assert detail.latest_code is None
    assert detail.questions == []
    assert detail.attempts == []
    assert detail.mastery == []
    assert detail.session.document_count == 0


def test_get_session_detail_owner_scope_returns_none(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "detail_owner.db"))
    session = db.create_session("CS", "Intro", "python", Language.EN, owner_id="owner-a")

    query_counter.clear()
    assert db.get_session_detail(session.id, owner_id="owner-b") is None
    assert len(query_counter) == 1


def test_dashboard_overview_empty_database(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "empty_dashboard.db"))

    query_counter.clear()
    overview = db.get_dashboard_overview(owner_id=None)

    assert overview["total_sessions"] == 0
    assert overview["total_documents"] == 0
    assert overview["total_questions"] == 0
    assert overview["total_attempts"] == 0
    assert overview["total_study_attempts"] == 0
    assert overview["repaired_misconceptions"] == 0
    assert overview["average_mastery"] is None
    assert overview["top_concepts"] == []
    assert overview["status_breakdown"] == {"MASTERED": 0, "PARTIAL": 0, "MISCONCEPTION": 0}
    # One counter statement + one weak-concept statement.
    assert len(query_counter) == 2


def test_dashboard_overview_counts_do_not_multiply_with_joins(tmp_path, query_counter):
    db = Database(db_path=str(tmp_path / "dashboard_counts.db"))
    session = db.create_session("CS", "Binary Search", "python", Language.EN, owner_id="owner-a")
    _add_document(db, session.id, "doc-a", _iso(-50))
    _add_document(db, session.id, "doc-b", _iso(-40))
    _add_document(db, session.id, "doc-c", _iso(-30))
    _add_code(db, session.id, "code-a", "x = 1", _iso(-25))
    _add_question(db, session.id, "code-a", "q-a", _iso(-20))
    _add_question(db, session.id, "code-a", "q-b", _iso(-15))
    _add_attempt(db, session.id, "q-a", "a-a", _iso(-10))
    _add_attempt(db, session.id, "q-b", "a-b", _iso(-9))
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO concept_mastery (session_id, concept_tag, mastery_score, attempts_count, updated_at) VALUES (?, 'concept', 50, 2, ?)",
            (session.id, _iso()),
        )
        conn.execute(
            """
            INSERT INTO study_questions (
                id, session_id, concept_tag, question, question_type, difficulty,
                expected_reasoning_json, citation_json, language, created_at
            ) VALUES ('sq-1', ?, 'concept', 'Why?', 'why', 'medium', '[]', ?, 'en', ?)
            """,
            (session.id, _citation(), _iso()),
        )
        for attempt_id, status, repaired in (("sa-1", "MASTERED", 1), ("sa-2", "PARTIAL", 0), ("sa-3", "MASTERED", 0)):
            conn.execute(
                """
                INSERT INTO study_attempts (
                    id, question_id, session_id, student_answer, status, score_delta,
                    feedback, reasoning_checks_json, citation_json, repaired, created_at
                ) VALUES (?, 'sq-1', ?, 'answer', ?, 10, 'feedback', '[]', ?, ?, ?)
                """,
                (attempt_id, session.id, status, _citation(), repaired, _iso()),
            )

    query_counter.clear()
    overview = db.get_dashboard_overview(owner_id="owner-a")

    assert len(query_counter) == 2
    assert overview["total_sessions"] == 1
    assert overview["total_documents"] == 3
    assert overview["total_questions"] == 2
    assert overview["total_attempts"] == 2
    assert overview["status_breakdown"]["PARTIAL"] == 2
    assert overview["total_study_attempts"] == 3
    assert overview["study_status_breakdown"]["MASTERED"] == 2
    assert overview["study_status_breakdown"]["PARTIAL"] == 1
    assert overview["repaired_misconceptions"] == 1
    assert overview["average_mastery"] == 50.0
    assert overview["top_concepts"] == [
        {"concept_tag": "concept", "avg_score": 50.0, "attempts": 2}
    ]


def test_dashboard_overview_global_matches_owner_when_single_owner(tmp_path):
    db = Database(db_path=str(tmp_path / "dashboard_scope.db"))
    session = db.create_session("CS", "Binary Search", "python", Language.EN, owner_id="owner-a")
    _add_code(db, session.id, "code-a", "x = 1", _iso(-10))
    _add_question(db, session.id, "code-a", "q-a", _iso())
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO concept_mastery (session_id, concept_tag, mastery_score, attempts_count, updated_at) VALUES (?, 'concept', 70, 1, ?)",
            (session.id, _iso()),
        )

    scoped = db.get_dashboard_overview(owner_id="owner-a")
    other = db.get_dashboard_overview(owner_id="owner-b")
    everything = db.get_dashboard_overview(owner_id=None)

    assert scoped["total_sessions"] == 1
    assert scoped["total_questions"] == 1
    assert other["total_sessions"] == 0
    assert other["top_concepts"] == []
    assert everything["total_sessions"] == 1
    assert everything["average_mastery"] == 70.0
