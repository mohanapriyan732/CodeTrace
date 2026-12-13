import json
import re
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

import numpy as np

from app.config import get_settings
from app.db_backend import PostgresBackend, SqliteBackend
from app.schemas import (
    AttemptHistoryItem,
    CodeSubmitResponse,
    ConceptMasteryItem,
    DocumentChunk,
    EvaluationStatus,
    Language,
    LLMReasoningCheck,
    ReviewItemResponse,
    ReviewRecordResponse,
    SessionDetailResponse,
    SessionResponse,
    StudyQuestionResponse,
    VerifiedCitation,
    VivaQuestionResponse,
)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def normalize_concept_tag(concept_tag: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", (concept_tag or "").strip().lower())
    normalized = normalized.strip("-")
    return (normalized or "general-concept")[:100]


REVIEW_INTERVAL_DAYS = {1: 1, 2: 3, 3: 7}

# Session rows plus the two derived counts the API exposes. Correlated scalar
# subqueries keep the result to exactly one row per session on both SQLite and
# PostgreSQL, so document/code counts cannot multiply each other.
_SESSION_SELECT = """
    SELECT s.*,
        (SELECT COUNT(*) FROM documents d WHERE d.session_id = s.id) AS document_count,
        (SELECT COUNT(*) FROM code_submissions c WHERE c.session_id = s.id) AS code_count
    FROM sessions s
"""


class Database:
    def __init__(self, db_path: str | None = None, database_url: str | None = None) -> None:
        settings = get_settings()
        # An explicit db_path always means SQLite (tests/local development).
        if db_path:
            self.database_url = ""
            self.db_path = db_path
        else:
            self.database_url = (database_url if database_url is not None else settings.database_url).strip()
            self.db_path = settings.database_path
        self.is_postgres = bool(self.database_url)
        self._backend = (
            PostgresBackend(
                self.database_url,
                max_pool_size=settings.database_pool_size,
                timeout_seconds=settings.database_timeout_seconds,
            )
            if self.is_postgres
            else SqliteBackend(self.db_path)
        )
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[object]:
        if self.is_postgres:
            with self._backend.connection() as conn:
                try:
                    yield conn
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
            return

        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def health(self) -> bool:
        if self.is_postgres:
            return self._backend.health()
        try:
            with self.connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL DEFAULT 'legacy',
                    subject TEXT NOT NULL,
                    assignment TEXT NOT NULL,
                    programming_language TEXT NOT NULL,
                    feedback_language TEXT NOT NULL DEFAULT 'en',
                    created_at TEXT NOT NULL,
                    detected_subject TEXT,
                    detected_assignment TEXT,
                    detected_programming_languages_json TEXT,
                    detected_concepts_json TEXT,
                    detection_confidence TEXT,
                    metadata_confirmed INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    page_count INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    embedding_provider TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'pdf',
                    storage_key TEXT,
                    content_type TEXT,
                    size_bytes INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS document_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    document_name TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    char_count INTEGER NOT NULL,
                    embedding_json TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_chunks_session ON document_chunks(session_id);

                CREATE TABLE IF NOT EXISTS code_submissions (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    language TEXT NOT NULL,
                    code TEXT NOT NULL,
                    line_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS viva_questions (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    code_id TEXT NOT NULL,
                    target_line INTEGER NOT NULL,
                    target_line_code TEXT NOT NULL,
                    concept_tag TEXT NOT NULL,
                    question TEXT NOT NULL,
                    expected_reasoning_json TEXT NOT NULL,
                    citation_json TEXT NOT NULL,
                    language TEXT NOT NULL,
                    prioritized_weak_concept TEXT,
                    review_id TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY (code_id) REFERENCES code_submissions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS answer_attempts (
                    id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    student_answer TEXT NOT NULL,
                    status TEXT NOT NULL,
                    score_delta INTEGER NOT NULL,
                    feedback TEXT NOT NULL,
                    reasoning_checks_json TEXT NOT NULL,
                    citation_json TEXT NOT NULL,
                    socratic_hint TEXT,
                    misconception_summary TEXT,
                    evidence_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (question_id) REFERENCES viva_questions(id) ON DELETE CASCADE,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS concept_mastery (
                    session_id TEXT NOT NULL,
                    concept_tag TEXT NOT NULL,
                    mastery_score INTEGER NOT NULL DEFAULT 50,
                    attempts_count INTEGER NOT NULL DEFAULT 0,
                    mastered_count INTEGER NOT NULL DEFAULT 0,
                    partial_count INTEGER NOT NULL DEFAULT 0,
                    misconception_count INTEGER NOT NULL DEFAULT 0,
                    last_status TEXT,
                    review_interval_days INTEGER NOT NULL DEFAULT 1,
                    review_count INTEGER NOT NULL DEFAULT 0,
                    next_review_at TEXT,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (session_id, concept_tag),
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS document_topics (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    subject TEXT,
                    summary TEXT NOT NULL DEFAULT '',
                    concepts_json TEXT NOT NULL,
                    page_start INTEGER,
                    page_end INTEGER,
                    confidence TEXT NOT NULL DEFAULT 'medium',
                    source TEXT NOT NULL DEFAULT 'heuristic',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_topics_session ON document_topics(session_id);

                CREATE TABLE IF NOT EXISTS study_questions (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    topic_id TEXT,
                    concept_tag TEXT NOT NULL,
                    question TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    expected_reasoning_json TEXT NOT NULL,
                    rubric_json TEXT,
                    citation_json TEXT NOT NULL,
                    language TEXT NOT NULL,
                    difficulty_reason TEXT NOT NULL DEFAULT '',
                    generation_source TEXT NOT NULL DEFAULT 'ai',
                    parent_attempt_id TEXT,
                    review_id TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY (topic_id) REFERENCES document_topics(id) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_study_questions_session ON study_questions(session_id);

                CREATE TABLE IF NOT EXISTS study_attempts (
                    id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    student_answer TEXT NOT NULL,
                    status TEXT NOT NULL,
                    score_delta INTEGER NOT NULL,
                    feedback TEXT NOT NULL,
                    reasoning_checks_json TEXT NOT NULL,
                    citation_json TEXT NOT NULL,
                    socratic_hint TEXT,
                    misconception_summary TEXT,
                    reasoning_quality TEXT NOT NULL DEFAULT 'developing',
                    correct_points_json TEXT,
                    missing_points_json TEXT,
                    incorrect_claims_json TEXT,
                    evidence_json TEXT,
                    repair_of_attempt_id TEXT,
                    repaired INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (question_id) REFERENCES study_questions(id) ON DELETE CASCADE,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_study_attempts_session ON study_attempts(session_id);

                CREATE TABLE IF NOT EXISTS spaced_reviews (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    concept_tag TEXT NOT NULL,
                    topic_id TEXT,
                    topic_title TEXT NOT NULL,
                    material_id TEXT NOT NULL DEFAULT '',
                    material_title TEXT NOT NULL DEFAULT '',
                    origin TEXT NOT NULL DEFAULT 'study',
                    stage INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'active',
                    next_review_at TEXT,
                    last_score INTEGER,
                    last_status TEXT,
                    last_question_id TEXT,
                    last_reviewed_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY (topic_id) REFERENCES document_topics(id) ON DELETE SET NULL
                );

                CREATE UNIQUE INDEX IF NOT EXISTS idx_reviews_identity
                    ON spaced_reviews(session_id, concept_tag, material_id);
                CREATE INDEX IF NOT EXISTS idx_reviews_session_due
                    ON spaced_reviews(session_id, status, next_review_at);
                """
            )
            session_columns = {row["name"] for row in conn.execute("PRAGMA table_info(sessions)").fetchall()}
            if "owner_id" not in session_columns:
                conn.execute("ALTER TABLE sessions ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'legacy'")
            for col, ddl in {
                "detected_subject": "ALTER TABLE sessions ADD COLUMN detected_subject TEXT",
                "detected_assignment": "ALTER TABLE sessions ADD COLUMN detected_assignment TEXT",
                "detected_programming_languages_json": "ALTER TABLE sessions ADD COLUMN detected_programming_languages_json TEXT",
                "detected_concepts_json": "ALTER TABLE sessions ADD COLUMN detected_concepts_json TEXT",
                "detection_confidence": "ALTER TABLE sessions ADD COLUMN detection_confidence TEXT",
                "metadata_confirmed": "ALTER TABLE sessions ADD COLUMN metadata_confirmed INTEGER NOT NULL DEFAULT 0",
            }.items():
                if col not in session_columns:
                    conn.execute(ddl)
            attempt_columns = {row["name"] for row in conn.execute("PRAGMA table_info(answer_attempts)").fetchall()}
            if "evidence_json" not in attempt_columns:
                conn.execute("ALTER TABLE answer_attempts ADD COLUMN evidence_json TEXT")

            study_question_columns = {row["name"] for row in conn.execute("PRAGMA table_info(study_questions)").fetchall()}
            if "review_id" not in study_question_columns:
                conn.execute("ALTER TABLE study_questions ADD COLUMN review_id TEXT")
            viva_question_columns = {row["name"] for row in conn.execute("PRAGMA table_info(viva_questions)").fetchall()}
            if "review_id" not in viva_question_columns:
                conn.execute("ALTER TABLE viva_questions ADD COLUMN review_id TEXT")

            document_columns = {row["name"] for row in conn.execute("PRAGMA table_info(documents)").fetchall()}
            if "source_type" not in document_columns:
                conn.execute("ALTER TABLE documents ADD COLUMN source_type TEXT NOT NULL DEFAULT 'pdf'")
            for col, ddl in {
                "storage_key": "ALTER TABLE documents ADD COLUMN storage_key TEXT",
                "content_type": "ALTER TABLE documents ADD COLUMN content_type TEXT",
                "size_bytes": "ALTER TABLE documents ADD COLUMN size_bytes INTEGER",
            }.items():
                if col not in document_columns:
                    conn.execute(ddl)

            mastery_columns = {row["name"] for row in conn.execute("PRAGMA table_info(concept_mastery)").fetchall()}
            for col, ddl in {
                "review_interval_days": "ALTER TABLE concept_mastery ADD COLUMN review_interval_days INTEGER NOT NULL DEFAULT 1",
                "review_count": "ALTER TABLE concept_mastery ADD COLUMN review_count INTEGER NOT NULL DEFAULT 0",
                "next_review_at": "ALTER TABLE concept_mastery ADD COLUMN next_review_at TEXT",
            }.items():
                if col not in mastery_columns:
                    conn.execute(ddl)

    def create_session(
        self,
        subject: str,
        assignment: str,
        programming_language: str,
        feedback_language: Language,
        owner_id: str = "legacy",
    ) -> SessionResponse:
        session_id = str(uuid.uuid4())[:12]
        now = _utc_now()
        subject = subject.strip() or "Untitled Subject"
        assignment = assignment.strip() or "Untitled Assignment"
        programming_language = programming_language.strip() or "unspecified"
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (id, owner_id, subject, assignment, programming_language, feedback_language, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (session_id, owner_id, subject, assignment, programming_language, feedback_language.value, now),
            )
        return SessionResponse(
            id=session_id,
            subject=subject,
            assignment=assignment,
            programming_language=programming_language,
            feedback_language=feedback_language,
            created_at=datetime.fromisoformat(now),
            document_count=0,
            code_submitted=False,
        )

    def _row_to_session(self, row, doc_count: int, code_count: int) -> SessionResponse:
        def _j(v, default):
            if not v:
                return default
            try:
                return json.loads(v)
            except Exception:
                return default
        return SessionResponse(
            id=row["id"],
            subject=row["subject"],
            assignment=row["assignment"],
            programming_language=row["programming_language"],
            feedback_language=Language(row["feedback_language"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            document_count=doc_count,
            code_submitted=code_count > 0,
            detected_subject=row["detected_subject"],
            detected_assignment=row["detected_assignment"],
            detected_programming_languages=_j(row["detected_programming_languages_json"], []),
            detected_concepts=_j(row["detected_concepts_json"], []),
            detection_confidence=row["detection_confidence"],
            metadata_confirmed=bool(row["metadata_confirmed"]),
        )

    def get_session(self, session_id: str, owner_id: str | None = None) -> SessionResponse | None:
        with self.connect() as conn:
            if owner_id:
                row = conn.execute(
                    _SESSION_SELECT + " WHERE s.id = ? AND s.owner_id = ?",
                    (session_id, owner_id),
                ).fetchone()
            else:
                row = conn.execute(
                    _SESSION_SELECT + " WHERE s.id = ?",
                    (session_id,),
                ).fetchone()
            if not row:
                return None
        return self._row_to_session(row, row["document_count"], row["code_count"])

    def list_sessions(self, owner_id: str | None = None) -> list[SessionResponse]:
        with self.connect() as conn:
            if owner_id:
                rows = conn.execute(
                    _SESSION_SELECT + " WHERE s.owner_id = ? ORDER BY s.created_at DESC",
                    (owner_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    _SESSION_SELECT + " ORDER BY s.created_at DESC"
                ).fetchall()
        return [
            self._row_to_session(row, row["document_count"], row["code_count"])
            for row in rows
        ]

    def get_session_detail(self, session_id: str, owner_id: str | None = None) -> SessionDetailResponse | None:
        """Load a session and every derived record in one pooled connection.

        The collections stay in separate statements so each keeps its existing
        filtering/ordering; sharing one connection removes the repeated
        acquisition overhead that the per-collection helpers used to add.
        """
        with self.connect() as conn:
            if owner_id:
                session_row = conn.execute(
                    _SESSION_SELECT + " WHERE s.id = ? AND s.owner_id = ?",
                    (session_id, owner_id),
                ).fetchone()
            else:
                session_row = conn.execute(
                    _SESSION_SELECT + " WHERE s.id = ?",
                    (session_id,),
                ).fetchone()
            if not session_row:
                return None

            document_rows = conn.execute(
                "SELECT id, session_id, filename, page_count, chunk_count, embedding_provider, source_type, created_at FROM documents WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
            code_row = conn.execute(
                "SELECT id, language, code, line_count, created_at FROM code_submissions WHERE session_id = ? ORDER BY created_at DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            question_rows = conn.execute(
                "SELECT * FROM viva_questions WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
            attempt_rows = conn.execute(
                """
                SELECT a.*, q.target_line, q.concept_tag, q.question
                FROM answer_attempts a
                JOIN viva_questions q ON a.question_id = q.id
                WHERE a.session_id = ?
                ORDER BY a.created_at DESC
                """,
                (session_id,),
            ).fetchall()
            mastery_rows = conn.execute(
                """
                SELECT * FROM concept_mastery
                WHERE session_id = ?
                ORDER BY mastery_score ASC, updated_at DESC
                """,
                (session_id,),
            ).fetchall()

        latest_code = None
        if code_row:
            code_text = code_row["code"]
            latest_code = CodeSubmitResponse(
                code_id=code_row["id"],
                session_id=session_id,
                language=code_row["language"],
                line_count=code_row["line_count"],
                numbered_preview=[f"{i + 1}: {ln}" for i, ln in enumerate(code_text.splitlines())],
                created_at=datetime.fromisoformat(code_row["created_at"]),
            )

        return SessionDetailResponse(
            session=self._row_to_session(session_row, session_row["document_count"], session_row["code_count"]),
            documents=[dict(row) for row in document_rows],
            latest_code=latest_code,
            questions=self._questions_from_rows(question_rows),
            attempts=self._attempts_from_rows(attempt_rows),
            mastery=self._mastery_from_rows(mastery_rows),
        )

    def update_session_detected_metadata(self, session_id: str, *, detected_subject: str | None, detected_assignment: str | None, detected_programming_languages: list[str], detected_concepts: list[str], detection_confidence: str | None) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                SET detected_subject=?, detected_assignment=?, detected_programming_languages_json=?, detected_concepts_json=?, detection_confidence=?
                WHERE id=?
                """ ,
                (detected_subject, detected_assignment, json.dumps(detected_programming_languages), json.dumps(detected_concepts), detection_confidence, session_id),
            )

    def update_session_language(self, session_id: str, language: Language) -> SessionResponse | None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE sessions SET feedback_language = ? WHERE id = ?",
                (language.value, session_id),
            )
        return self.get_session(session_id)

    def update_session_metadata(self, session_id: str, *, subject: str, assignment: str, programming_language: str, detected_metadata_confirmed: bool) -> SessionResponse | None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                SET subject=?, assignment=?, programming_language=?, metadata_confirmed=?
                WHERE id=?
                """ ,
                (subject.strip(), assignment.strip(), programming_language.strip(), 1 if detected_metadata_confirmed else 0, session_id),
            )
        return self.get_session(session_id)

    def _insert_document_and_chunks(
        self,
        conn,
        *,
        document_id: str,
        session_id: str,
        filename: str,
        page_count: int,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
        embedding_provider: str,
        source_type: str,
        storage_key: str | None,
        content_type: str | None,
        size_bytes: int | None,
        now: str,
    ) -> None:
        conn.execute(
            """
            INSERT INTO documents (
                id, session_id, filename, page_count, chunk_count, embedding_provider,
                source_type, storage_key, content_type, size_bytes, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                document_id,
                session_id,
                filename,
                page_count,
                len(chunks),
                embedding_provider,
                source_type,
                storage_key,
                content_type,
                size_bytes,
                now,
            ),
        )
        for chunk, vec in zip(chunks, embeddings):
            conn.execute(
                """
                INSERT INTO document_chunks (
                    chunk_id, document_id, session_id, document_name, page_number,
                    chunk_index, text, char_count, embedding_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk.chunk_id,
                    chunk.document_id,
                    session_id,
                    chunk.document_name,
                    chunk.page_number,
                    chunk.chunk_index,
                    chunk.text,
                    chunk.char_count,
                    json.dumps(vec.tolist()),
                ),
            )

    def save_document_and_chunks(
        self,
        document_id: str,
        session_id: str,
        filename: str,
        page_count: int,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
        embedding_provider: str,
        source_type: str = "pdf",
        storage_key: str | None = None,
        content_type: str | None = None,
        size_bytes: int | None = None,
    ) -> None:
        with self.connect() as conn:
            self._insert_document_and_chunks(
                conn,
                document_id=document_id,
                session_id=session_id,
                filename=filename,
                page_count=page_count,
                chunks=chunks,
                embeddings=embeddings,
                embedding_provider=embedding_provider,
                source_type=source_type,
                storage_key=storage_key,
                content_type=content_type,
                size_bytes=size_bytes,
                now=_utc_now(),
            )

    def save_document_chunks_and_topics(
        self,
        *,
        document_id: str,
        session_id: str,
        filename: str,
        page_count: int,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
        embedding_provider: str,
        source_type: str,
        storage_key: str | None,
        content_type: str | None,
        size_bytes: int | None,
        document_title: str,
        subject: str,
        topics: list[dict],
        source: str,
        confidence: str,
    ) -> list[dict]:
        """Persist a material and its topic map in one transaction.

        A document must never be visible without the topics that make it usable.
        Either every row is committed, or the session is left unchanged.
        """
        now = _utc_now()
        with self.connect() as conn:
            self._insert_document_and_chunks(
                conn,
                document_id=document_id,
                session_id=session_id,
                filename=filename,
                page_count=page_count,
                chunks=chunks,
                embeddings=embeddings,
                embedding_provider=embedding_provider,
                source_type=source_type,
                storage_key=storage_key,
                content_type=content_type,
                size_bytes=size_bytes,
                now=now,
            )
            return self._insert_topics(
                conn,
                session_id=session_id,
                document_id=document_id,
                document_title=document_title,
                subject=subject,
                topics=topics,
                source=source,
                confidence=confidence,
                now=now,
            )

    def replace_document_chunks(
        self,
        document_id: str,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
        embedding_provider: str,
    ) -> int:
        """Rebuild chunks/embeddings for one document after a storage recovery."""
        with self.connect() as conn:
            document = conn.execute(
                "SELECT session_id FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
            if not document:
                raise ValueError("Document not found for chunk rebuild.")
            session_id = document["session_id"]
            conn.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
            for chunk, vec in zip(chunks, embeddings):
                conn.execute(
                    """
                    INSERT INTO document_chunks (
                        chunk_id, document_id, session_id, document_name, page_number,
                        chunk_index, text, char_count, embedding_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chunk.chunk_id,
                        chunk.document_id,
                        session_id,
                        chunk.document_name,
                        chunk.page_number,
                        chunk.chunk_index,
                        chunk.text,
                        chunk.char_count,
                        json.dumps(vec.tolist()),
                    ),
                )
            conn.execute(
                "UPDATE documents SET chunk_count = ?, embedding_provider = ? WHERE id = ?",
                (len(chunks), embedding_provider, document_id),
            )
        return len(chunks)

    def list_documents(self, session_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, session_id, filename, page_count, chunk_count, embedding_provider, source_type, created_at FROM documents WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_document(self, session_id: str, document_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE id = ? AND session_id = ?",
                (document_id, session_id),
            ).fetchone()
        return dict(row) if row else None

    def get_session_documents(self, session_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, filename, source_type FROM documents WHERE session_id = ?",
                (session_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_document(self, session_id: str, document_id: str) -> bool:
        """Delete a document and every derived row while preserving other documents."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id FROM documents WHERE id = ? AND session_id = ?",
                (document_id, session_id),
            ).fetchone()
            if not row:
                return False
            topic_ids = [
                r["id"]
                for r in conn.execute(
                    "SELECT id FROM document_topics WHERE document_id = ? AND session_id = ?",
                    (document_id, session_id),
                ).fetchall()
            ]
            # Remove every learning record derived from this document: questions tied
            # to its topics, and questions/attempts whose verified citation points at it.
            if topic_ids:
                placeholders = ",".join("?" for _ in topic_ids)
                condition = f"(topic_id IN ({placeholders}) OR json_extract(citation_json, '$.document_id') = ?)"
                params: list[object] = [*topic_ids, document_id]
            else:
                condition = "(json_extract(citation_json, '$.document_id') = ?)"
                params = [document_id]
            conn.execute(
                f"""
                DELETE FROM study_attempts
                WHERE session_id = ? AND question_id IN (
                    SELECT id FROM study_questions WHERE session_id = ? AND {condition}
                )
                """,
                (session_id, session_id, *params),
            )
            conn.execute(
                f"DELETE FROM study_questions WHERE session_id = ? AND {condition}",
                (session_id, *params),
            )
            conn.execute(
                "DELETE FROM answer_attempts WHERE session_id = ? AND json_extract(citation_json, '$.document_id') = ?",
                (session_id, document_id),
            )
            conn.execute(
                "DELETE FROM viva_questions WHERE session_id = ? AND json_extract(citation_json, '$.document_id') = ?",
                (session_id, document_id),
            )
            conn.execute("DELETE FROM document_topics WHERE document_id = ?", (document_id,))
            conn.execute("DELETE FROM documents WHERE id = ? AND session_id = ?", (document_id, session_id))
        return True

    def delete_session(self, session_id: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
            if not row:
                return False
            conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        return True

    def get_session_chunks(self, session_id: str) -> tuple[list[DocumentChunk], np.ndarray | None, str]:
        with self.connect() as conn:
            doc_row = conn.execute(
                "SELECT embedding_provider FROM documents WHERE session_id = ? ORDER BY created_at DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            provider = doc_row["embedding_provider"] if doc_row else "local-tfidf-ngram"
            rows = conn.execute(
                "SELECT * FROM document_chunks WHERE session_id = ? ORDER BY page_number ASC, chunk_index ASC",
                (session_id,),
            ).fetchall()

        if not rows:
            return [], None, provider

        chunks: list[DocumentChunk] = []
        vecs: list[list[float]] = []
        for r in rows:
            chunks.append(
                DocumentChunk(
                    chunk_id=r["chunk_id"],
                    document_id=r["document_id"],
                    document_name=r["document_name"],
                    page_number=r["page_number"],
                    chunk_index=r["chunk_index"],
                    text=r["text"],
                    char_count=r["char_count"],
                )
            )
            vecs.append(json.loads(r["embedding_json"]))

        dims = {len(v) for v in vecs}
        if len(dims) != 1:
            return chunks, None, "local-tfidf-ngram"
        return chunks, np.array(vecs, dtype=np.float32), provider

    # ---- Material-first study mode ----

    def _insert_topics(
        self,
        conn,
        *,
        session_id: str,
        document_id: str,
        document_title: str,
        subject: str,
        topics: list[dict],
        source: str,
        confidence: str,
        now: str,
    ) -> list[dict]:
        # Replace, never append: retries/recovery cannot duplicate a topic map.
        conn.execute(
            "DELETE FROM document_topics WHERE document_id = ? AND session_id = ?",
            (document_id, session_id),
        )
        saved: list[dict] = []
        for topic in topics:
            topic_id = str(uuid.uuid4())[:12]
            concepts = [str(c)[:120] for c in (topic.get("concepts") or [])][:8]
            conn.execute(
                """
                INSERT INTO document_topics (
                    id, document_id, session_id, title, subject, summary, concepts_json,
                    page_start, page_end, confidence, source, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_id,
                    document_id,
                    session_id,
                    str(topic.get("title") or document_title)[:120],
                    (subject or "")[:80],
                    str(topic.get("summary") or "")[:600],
                    json.dumps(concepts),
                    topic.get("page_start"),
                    topic.get("page_end"),
                    str(topic.get("confidence") or confidence or "medium")[:20],
                    source,
                    now,
                ),
            )
            saved.append(
                {
                    "topic_id": topic_id,
                    "document_id": document_id,
                    "document_name": document_title,
                    "title": str(topic.get("title") or document_title)[:120],
                    "subject": subject,
                    "summary": str(topic.get("summary") or "")[:600],
                    "concepts": concepts,
                    "page_start": topic.get("page_start"),
                    "page_end": topic.get("page_end"),
                    "confidence": str(topic.get("confidence") or confidence or "medium")[:20],
                    "source": source,
                }
            )
        return saved

    def save_topics(
        self,
        session_id: str,
        document_id: str,
        document_title: str,
        subject: str,
        topics: list[dict],
        source: str,
        confidence: str,
    ) -> list[dict]:
        with self.connect() as conn:
            return self._insert_topics(
                conn,
                session_id=session_id,
                document_id=document_id,
                document_title=document_title,
                subject=subject,
                topics=topics,
                source=source,
                confidence=confidence,
                now=_utc_now(),
            )

    def list_topics(self, session_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT t.*, d.filename AS document_name
                FROM document_topics t
                JOIN documents d ON d.id = t.document_id
                WHERE t.session_id = ?
                ORDER BY d.created_at DESC, t.page_start ASC, t.created_at ASC
                """,
                (session_id,),
            ).fetchall()
        topics: list[dict] = []
        for r in rows:
            try:
                concepts = json.loads(r["concepts_json"])
            except Exception:
                concepts = []
            topics.append(
                {
                    "topic_id": r["id"],
                    "document_id": r["document_id"],
                    "document_name": r["document_name"],
                    "title": r["title"],
                    "subject": r["subject"],
                    "summary": r["summary"],
                    "concepts": concepts,
                    "page_start": r["page_start"],
                    "page_end": r["page_end"],
                    "confidence": r["confidence"],
                    "source": r["source"],
                }
            )
        return topics

    def get_topic(self, session_id: str, topic_id: str) -> dict | None:
        return next((t for t in self.list_topics(session_id) if t["topic_id"] == topic_id), None)

    def save_study_question(
        self,
        session_id: str,
        topic_id: str | None,
        concept_tag: str,
        question: str,
        question_type: str,
        difficulty: str,
        expected_reasoning_points: list[str],
        rubric: dict,
        citation: VerifiedCitation,
        language: Language,
        difficulty_reason: str = "",
        generation_source: str = "ai",
        parent_attempt_id: str | None = None,
        review_id: str | None = None,
    ) -> StudyQuestionResponse:
        qid = str(uuid.uuid4())[:12]
        now = _utc_now()
        concept_tag = normalize_concept_tag(concept_tag)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO study_questions (
                    id, session_id, topic_id, concept_tag, question, question_type, difficulty,
                    expected_reasoning_json, rubric_json, citation_json, language,
                    difficulty_reason, generation_source, parent_attempt_id, review_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    qid,
                    session_id,
                    topic_id,
                    concept_tag,
                    question,
                    question_type,
                    difficulty,
                    json.dumps(expected_reasoning_points),
                    json.dumps(rubric or {}),
                    citation.model_dump_json(),
                    language.value,
                    difficulty_reason,
                    generation_source,
                    parent_attempt_id,
                    review_id,
                    now,
                ),
            )
        return StudyQuestionResponse(
            question_id=qid,
            session_id=session_id,
            topic_id=topic_id,
            concept_tag=concept_tag,
            question=question,
            question_type=question_type,
            difficulty=difficulty,
            expected_reasoning_points=expected_reasoning_points,
            citation=citation,
            language=language,
            difficulty_reason=difficulty_reason,
            generation_source=generation_source,
            parent_attempt_id=parent_attempt_id,
            review_id=review_id,
            created_at=datetime.fromisoformat(now),
        )

    def get_study_question(self, question_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM study_questions WHERE id = ?", (question_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["expected_reasoning_points"] = json.loads(row["expected_reasoning_json"])
        data["rubric"] = json.loads(row["rubric_json"]) if row["rubric_json"] else {}
        data["citation"] = VerifiedCitation.model_validate_json(row["citation_json"])
        return data

    def list_study_questions(self, session_id: str) -> list[StudyQuestionResponse]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM study_questions WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        return [
            StudyQuestionResponse(
                question_id=r["id"],
                session_id=r["session_id"],
                topic_id=r["topic_id"],
                concept_tag=r["concept_tag"],
                question=r["question"],
                question_type=r["question_type"],
                difficulty=r["difficulty"],
                expected_reasoning_points=json.loads(r["expected_reasoning_json"]),
                citation=VerifiedCitation.model_validate_json(r["citation_json"]),
                language=Language(r["language"]),
                difficulty_reason=r["difficulty_reason"],
                generation_source=r["generation_source"],
                parent_attempt_id=r["parent_attempt_id"],
                review_id=r["review_id"],
                created_at=datetime.fromisoformat(r["created_at"]),
            )
            for r in rows
        ]

    def get_recent_study_questions(self, session_id: str, concept_tag: str | None = None, limit: int = 6) -> list[str]:
        with self.connect() as conn:
            if concept_tag:
                rows = conn.execute(
                    """
                    SELECT question FROM study_questions
                    WHERE session_id = ? AND concept_tag = ?
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (session_id, normalize_concept_tag(concept_tag), limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT question FROM study_questions WHERE session_id = ? ORDER BY created_at DESC LIMIT ?",
                    (session_id, limit),
                ).fetchall()
        return [r["question"] for r in rows]

    def save_code(self, session_id: str, language: str, code: str) -> CodeSubmitResponse:
        code_id = str(uuid.uuid4())[:12]
        now = _utc_now()
        lines = code.splitlines()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO code_submissions (id, session_id, language, code, line_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (code_id, session_id, language, code, len(lines), now),
            )
        return CodeSubmitResponse(
            code_id=code_id,
            session_id=session_id,
            language=language,
            line_count=len(lines),
            numbered_preview=[f"{i + 1}: {ln}" for i, ln in enumerate(lines)],
            created_at=datetime.fromisoformat(now),
        )

    def get_latest_code(self, session_id: str) -> tuple[str, str, str, int, datetime] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, language, code, line_count, created_at FROM code_submissions WHERE session_id = ? ORDER BY created_at DESC LIMIT 1",
                (session_id,),
            ).fetchone()
        if not row:
            return None
        return row["id"], row["language"], row["code"], row["line_count"], datetime.fromisoformat(row["created_at"])

    def save_question(
        self,
        session_id: str,
        code_id: str,
        target_line: int,
        target_line_code: str,
        concept_tag: str,
        question: str,
        expected_reasoning_points: list[str],
        citation: VerifiedCitation,
        language: Language,
        prioritized_weak_concept: str | None,
        review_id: str | None = None,
    ) -> VivaQuestionResponse:
        concept_tag = normalize_concept_tag(concept_tag)
        qid = str(uuid.uuid4())[:12]
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO viva_questions (
                    id, session_id, code_id, target_line, target_line_code, concept_tag,
                    question, expected_reasoning_json, citation_json, language,
                    prioritized_weak_concept, review_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    qid,
                    session_id,
                    code_id,
                    target_line,
                    target_line_code,
                    concept_tag,
                    question,
                    json.dumps(expected_reasoning_points),
                    citation.model_dump_json(),
                    language.value,
                    prioritized_weak_concept,
                    review_id,
                    now,
                ),
            )
        return VivaQuestionResponse(
            question_id=qid,
            session_id=session_id,
            code_id=code_id,
            target_line=target_line,
            target_line_code=target_line_code,
            concept_tag=concept_tag,
            question=question,
            expected_reasoning_points=expected_reasoning_points,
            citation=citation,
            language=language,
            prioritized_weak_concept=prioritized_weak_concept,
            review_id=review_id,
            created_at=datetime.fromisoformat(now),
        )

    def get_question(self, question_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM viva_questions WHERE id = ?", (question_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["expected_reasoning_points"] = json.loads(row["expected_reasoning_json"])
        data["citation"] = VerifiedCitation.model_validate_json(row["citation_json"])
        return data

    @staticmethod
    def _questions_from_rows(rows) -> list[VivaQuestionResponse]:
        return [
            VivaQuestionResponse(
                question_id=r["id"],
                session_id=r["session_id"],
                code_id=r["code_id"],
                target_line=r["target_line"],
                target_line_code=r["target_line_code"],
                concept_tag=r["concept_tag"],
                question=r["question"],
                expected_reasoning_points=json.loads(r["expected_reasoning_json"]),
                citation=VerifiedCitation.model_validate_json(r["citation_json"]),
                language=Language(r["language"]),
                prioritized_weak_concept=r["prioritized_weak_concept"],
                created_at=datetime.fromisoformat(r["created_at"]),
            )
            for r in rows
        ]

    def list_questions(self, session_id: str) -> list[VivaQuestionResponse]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM viva_questions WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        return self._questions_from_rows(rows)

    def _apply_mastery(
        self,
        conn,
        session_id: str,
        concept_tag: str,
        status: EvaluationStatus,
        score_delta: int,
        now: str,
    ) -> int:
        concept_tag = normalize_concept_tag(concept_tag)
        existing = conn.execute(
            "SELECT * FROM concept_mastery WHERE session_id = ? AND concept_tag = ?",
            (session_id, concept_tag),
        ).fetchone()

        base_score = existing["mastery_score"] if existing else 50
        new_score = max(0, min(100, base_score + score_delta))
        attempts_count = (existing["attempts_count"] if existing else 0) + 1
        mastered_count = (existing["mastered_count"] if existing else 0) + (1 if status == EvaluationStatus.MASTERED else 0)
        partial_count = (existing["partial_count"] if existing else 0) + (1 if status == EvaluationStatus.PARTIAL else 0)
        misconception_count = (existing["misconception_count"] if existing else 0) + (
            1 if status == EvaluationStatus.MISCONCEPTION else 0
        )
        conn.execute(
            """
            INSERT INTO concept_mastery (
                session_id, concept_tag, mastery_score, attempts_count,
                mastered_count, partial_count, misconception_count, last_status, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id, concept_tag) DO UPDATE SET
                mastery_score = excluded.mastery_score,
                attempts_count = excluded.attempts_count,
                mastered_count = excluded.mastered_count,
                partial_count = excluded.partial_count,
                misconception_count = excluded.misconception_count,
                last_status = excluded.last_status,
                updated_at = excluded.updated_at
            """,
            (
                session_id,
                concept_tag,
                new_score,
                attempts_count,
                mastered_count,
                partial_count,
                misconception_count,
                status.value,
                now,
            ),
        )
        return new_score

    def record_attempt_and_update_mastery(
        self,
        question_id: str,
        session_id: str,
        concept_tag: str,
        student_answer: str,
        status: EvaluationStatus,
        score_delta: int,
        feedback: str,
        reasoning_checks: list[LLMReasoningCheck],
        citation: VerifiedCitation,
        socratic_hint: str | None,
        misconception_summary: str | None,
        evidence: dict | None = None,
    ) -> tuple[str, int, datetime]:
        concept_tag = normalize_concept_tag(concept_tag)
        attempt_id = str(uuid.uuid4())[:12]
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO answer_attempts (
                    id, question_id, session_id, student_answer, status, score_delta,
                    feedback, reasoning_checks_json, citation_json, socratic_hint,
                    misconception_summary, evidence_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    attempt_id,
                    question_id,
                    session_id,
                    student_answer,
                    status.value,
                    score_delta,
                    feedback,
                    json.dumps([c.model_dump() for c in reasoning_checks]),
                    citation.model_dump_json(),
                    socratic_hint,
                    misconception_summary,
                    json.dumps(evidence) if evidence is not None else None,
                    now,
                ),
            )

            new_score = self._apply_mastery(conn, session_id, concept_tag, status, score_delta, now)
        return attempt_id, new_score, datetime.fromisoformat(now)

    def record_study_attempt(
        self,
        question_id: str,
        session_id: str,
        concept_tag: str,
        student_answer: str,
        status: EvaluationStatus,
        score_delta: int,
        feedback: str,
        reasoning_checks: list[LLMReasoningCheck],
        citation: VerifiedCitation,
        socratic_hint: str | None,
        misconception_summary: str | None,
        reasoning_quality: str,
        correct_points: list[str],
        missing_points: list[str],
        incorrect_claims: list[str],
        evidence: dict | None,
        repair_of_attempt_id: str | None = None,
    ) -> tuple[str, int, datetime, bool]:
        concept_tag = normalize_concept_tag(concept_tag)
        attempt_id = str(uuid.uuid4())[:12]
        now = _utc_now()
        repaired = False
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO study_attempts (
                    id, question_id, session_id, student_answer, status, score_delta,
                    feedback, reasoning_checks_json, citation_json, socratic_hint,
                    misconception_summary, reasoning_quality, correct_points_json,
                    missing_points_json, incorrect_claims_json, evidence_json,
                    repair_of_attempt_id, repaired, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    attempt_id,
                    question_id,
                    session_id,
                    student_answer,
                    status.value,
                    score_delta,
                    feedback,
                    json.dumps([c.model_dump() for c in reasoning_checks]),
                    citation.model_dump_json(),
                    socratic_hint,
                    misconception_summary,
                    reasoning_quality,
                    json.dumps(correct_points),
                    json.dumps(missing_points),
                    json.dumps(incorrect_claims),
                    json.dumps(evidence) if evidence is not None else None,
                    repair_of_attempt_id,
                    0,
                    now,
                ),
            )
            new_score = self._apply_mastery(conn, session_id, concept_tag, status, score_delta, now)
            if repair_of_attempt_id and status == EvaluationStatus.MASTERED:
                conn.execute(
                    "UPDATE study_attempts SET repaired = 1 WHERE id = ? AND session_id = ?",
                    (repair_of_attempt_id, session_id),
                )
                repaired = True
        return attempt_id, new_score, datetime.fromisoformat(now), repaired

    def list_study_attempts(self, session_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT a.*, q.question, q.concept_tag AS concept_tag,
                       q.concept_tag AS question_concept_tag,
                       q.question_type, q.citation_json AS question_citation_json
                FROM study_attempts a
                JOIN study_questions q ON a.question_id = q.id
                WHERE a.session_id = ?
                ORDER BY a.created_at DESC
                """,
                (session_id,),
            ).fetchall()
        attempts: list[dict] = []
        for r in rows:
            data = dict(r)
            for key, target in (
                ("reasoning_checks_json", "reasoning_checks"),
                ("correct_points_json", "correct_points"),
                ("missing_points_json", "missing_points"),
                ("incorrect_claims_json", "incorrect_claims"),
            ):
                try:
                    data[target] = json.loads(r[key]) if r[key] else []
                except Exception:
                    data[target] = []
            data["citation"] = VerifiedCitation.model_validate_json(r["citation_json"])
            data["evidence"] = json.loads(r["evidence_json"]) if r["evidence_json"] else None
            try:
                data["question_citation"] = VerifiedCitation.model_validate_json(r["question_citation_json"])
            except Exception:
                data["question_citation"] = None
            attempts.append(data)
        return attempts

    def get_study_attempt(self, attempt_id: str, session_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM study_attempts WHERE id = ? AND session_id = ?",
                (attempt_id, session_id),
            ).fetchone()
        if not row:
            return None
        data = dict(row)
        for key, target in (
            ("reasoning_checks_json", "reasoning_checks"),
            ("correct_points_json", "correct_points"),
            ("missing_points_json", "missing_points"),
            ("incorrect_claims_json", "incorrect_claims"),
        ):
            try:
                data[target] = json.loads(row[key]) if row[key] else []
            except Exception:
                data[target] = []
        data["citation"] = VerifiedCitation.model_validate_json(row["citation_json"])
        data["evidence"] = json.loads(row["evidence_json"]) if row["evidence_json"] else None
        return data

    def update_topic(
        self,
        session_id: str,
        topic_id: str,
        *,
        title: str | None = None,
        summary: str | None = None,
        concepts: list[str] | None = None,
        subject: str | None = None,
    ) -> dict | None:
        fields: list[str] = []
        values: list[object] = []
        if title is not None:
            fields.append("title = ?")
            values.append(title.strip()[:120])
        if summary is not None:
            fields.append("summary = ?")
            values.append(summary.strip()[:600])
        if concepts is not None:
            fields.append("concepts_json = ?")
            values.append(json.dumps([str(c).strip()[:120] for c in concepts if str(c).strip()][:8]))
        if subject is not None:
            fields.append("subject = ?")
            values.append(subject.strip()[:80])
        if not fields:
            return self.get_topic(session_id, topic_id)
        values.extend([topic_id, session_id])
        with self.connect() as conn:
            conn.execute(
                f"UPDATE document_topics SET {', '.join(fields)} WHERE id = ? AND session_id = ?",
                tuple(values),
            )
        return self.get_topic(session_id, topic_id)

    @staticmethod
    def _review_response_from_row(row, now: datetime) -> ReviewRecordResponse:
        row_keys = set(row.keys())
        next_at = datetime.fromisoformat(row["next_review_at"]) if row["next_review_at"] else None
        stage = int(row["stage"] or 1)
        material_id = row["material_id"] or ""
        document_name = row["document_name"] if "document_name" in row_keys else None
        return ReviewRecordResponse(
            id=row["id"],
            session_id=row["session_id"],
            session_subject=row["session_subject"] if "session_subject" in row_keys else "",
            session_assignment=row["session_assignment"] if "session_assignment" in row_keys else "",
            concept_tag=row["concept_tag"],
            topic_id=row["topic_id"],
            topic_title=row["topic_title"],
            material_id=material_id,
            material_title=row["material_title"] or document_name or "",
            material_available=bool(not material_id or document_name),
            stage=stage,
            status=row["status"],
            origin=row["origin"] or "study",
            next_review_at=next_at,
            last_score=row["last_score"],
            last_status=row["last_status"],
            last_reviewed_at=datetime.fromisoformat(row["last_reviewed_at"]) if row["last_reviewed_at"] else None,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            due=bool(row["status"] == "active" and next_at and next_at <= now),
            interval_days=REVIEW_INTERVAL_DAYS.get(stage, 1),
        )

    def list_spaced_reviews(
        self,
        owner_id: str | None = None,
        session_id: str | None = None,
    ) -> list[ReviewRecordResponse]:
        now = datetime.now(UTC)
        clauses: list[str] = []
        params: list[object] = []
        if owner_id is not None:
            clauses.append("s.owner_id = ?")
            params.append(owner_id)
        if session_id is not None:
            clauses.append("r.session_id = ?")
            params.append(session_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT r.*, s.subject AS session_subject, s.assignment AS session_assignment,
                       d.filename AS document_name
                FROM spaced_reviews r
                JOIN sessions s ON s.id = r.session_id
                LEFT JOIN documents d ON d.id = r.material_id
                {where}
                ORDER BY r.next_review_at ASC, r.created_at ASC
                """,
                tuple(params),
            ).fetchall()
        return [self._review_response_from_row(row, now) for row in rows]

    def get_spaced_review(self, review_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM spaced_reviews WHERE id = ?", (review_id,)).fetchone()
        return dict(row) if row else None

    def enroll_or_reset_spaced_review(
        self,
        *,
        session_id: str,
        concept_tag: str,
        topic_id: str | None,
        topic_title: str,
        material_id: str,
        material_title: str,
        origin: str,
        next_review_at: str,
        last_score: int | None,
        last_status: str | None,
    ) -> dict:
        now = _utc_now()
        concept_tag = normalize_concept_tag(concept_tag)
        review_id = str(uuid.uuid4())[:12]
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO spaced_reviews (
                    id, session_id, concept_tag, topic_id, topic_title, material_id,
                    material_title, origin, stage, status, next_review_at, last_score,
                    last_status, last_question_id, last_reviewed_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 'active', ?, ?, ?, NULL, NULL, ?, ?)
                ON CONFLICT(session_id, concept_tag, material_id) DO UPDATE SET
                    topic_id = excluded.topic_id,
                    topic_title = excluded.topic_title,
                    material_title = excluded.material_title,
                    origin = excluded.origin,
                    stage = 1,
                    status = 'active',
                    next_review_at = excluded.next_review_at,
                    last_score = excluded.last_score,
                    last_status = excluded.last_status,
                    last_question_id = NULL,
                    updated_at = excluded.updated_at
                """,
                (
                    review_id,
                    session_id,
                    concept_tag,
                    topic_id,
                    topic_title[:160],
                    material_id or "",
                    material_title[:200],
                    origin,
                    next_review_at,
                    last_score,
                    last_status,
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM spaced_reviews WHERE session_id = ? AND concept_tag = ? AND material_id = ?",
                (session_id, concept_tag, material_id or ""),
            ).fetchone()
        return dict(row)

    def update_spaced_review(
        self,
        review_id: str,
        *,
        stage: int,
        status: str,
        next_review_at: str | None,
        last_score: int | None,
        last_status: str | None,
        last_question_id: str | None,
    ) -> dict | None:
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE spaced_reviews
                SET stage = ?, status = ?, next_review_at = ?, last_score = ?,
                    last_status = ?, last_question_id = ?, last_reviewed_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (stage, status, next_review_at, last_score, last_status, last_question_id, now, now, review_id),
            )
            row = conn.execute("SELECT * FROM spaced_reviews WHERE id = ?", (review_id,)).fetchone()
        return dict(row) if row else None

    def fast_forward_spaced_review(self, review_id: str, owner_id: str) -> ReviewRecordResponse | None:
        now = datetime.now(UTC)
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT r.* FROM spaced_reviews r
                JOIN sessions s ON s.id = r.session_id
                WHERE r.id = ? AND s.owner_id = ? AND r.status = 'active'
                """,
                (review_id, owner_id),
            ).fetchone()
            if not row:
                return None
            conn.execute(
                "UPDATE spaced_reviews SET next_review_at = ?, updated_at = ? WHERE id = ?",
                (now.isoformat(), now.isoformat(), review_id),
            )
        items = self.list_spaced_reviews(owner_id=owner_id)
        return next((item for item in items if item.id == review_id), None)

    def get_review_items(self, session_id: str) -> list[ReviewItemResponse]:
        items = [item for item in self.list_spaced_reviews(session_id=session_id) if item.status == "active"]
        return [
            ReviewItemResponse(
                concept_tag=item.concept_tag,
                mastery_score=item.last_score or 0,
                attempts_count=0,
                last_status=EvaluationStatus(item.last_status) if item.last_status in {"MASTERED", "PARTIAL", "MISCONCEPTION"} else None,
                next_review_at=item.next_review_at,
                review_interval_days=item.interval_days,
                due=item.due,
                review_id=item.id,
                topic_title=item.topic_title,
                material_title=item.material_title,
                stage=item.stage,
                status=item.status,
            )
            for item in items
        ]

    def get_weak_concepts(self, session_id: str, threshold: int = 70) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT concept_tag FROM concept_mastery
                WHERE session_id = ? AND mastery_score < ?
                ORDER BY mastery_score ASC, misconception_count DESC, updated_at DESC
                """,
                (session_id, threshold),
            ).fetchall()
        return [r["concept_tag"] for r in rows]

    @staticmethod
    def _mastery_from_rows(rows) -> list[ConceptMasteryItem]:
        return [
            ConceptMasteryItem(
                concept_tag=r["concept_tag"],
                mastery_score=r["mastery_score"],
                attempts_count=r["attempts_count"],
                mastered_count=r["mastered_count"],
                partial_count=r["partial_count"],
                misconception_count=r["misconception_count"],
                last_status=EvaluationStatus(r["last_status"]) if r["last_status"] else None,
                updated_at=datetime.fromisoformat(r["updated_at"]),
            )
            for r in rows
        ]

    def get_mastery(self, session_id: str) -> list[ConceptMasteryItem]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM concept_mastery
                WHERE session_id = ?
                ORDER BY mastery_score ASC, updated_at DESC
                """,
                (session_id,),
            ).fetchall()
        return self._mastery_from_rows(rows)

    @staticmethod
    def _attempts_from_rows(rows) -> list[AttemptHistoryItem]:
        return [
            AttemptHistoryItem(
                attempt_id=r["id"],
                question_id=r["question_id"],
                target_line=r["target_line"],
                concept_tag=r["concept_tag"],
                question=r["question"],
                student_answer=r["student_answer"],
                status=EvaluationStatus(r["status"]),
                score_delta=r["score_delta"],
                feedback=r["feedback"],
                socratic_hint=r["socratic_hint"],
                citation=VerifiedCitation.model_validate_json(r["citation_json"]),
                created_at=datetime.fromisoformat(r["created_at"]),
            )
            for r in rows
        ]

    def list_attempts(self, session_id: str) -> list[AttemptHistoryItem]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT a.*, q.target_line, q.concept_tag, q.question
                FROM answer_attempts a
                JOIN viva_questions q ON a.question_id = q.id
                WHERE a.session_id = ?
                ORDER BY a.created_at DESC
                """,
                (session_id,),
            ).fetchall()
        return self._attempts_from_rows(rows)

    def get_dashboard_overview(self, owner_id: str | None = None) -> dict:
        # One scalar-subquery statement returns every counter, so the endpoint
        # makes a single round trip instead of one per metric. Scalar subqueries
        # keep each count independent (no join multiplication) and stay portable
        # between SQLite and PostgreSQL.
        if owner_id is None:
            counters_sql = """
                SELECT
                    (SELECT COUNT(*) FROM sessions) AS total_sessions,
                    (SELECT COUNT(*) FROM documents) AS total_documents,
                    (SELECT COUNT(*) FROM viva_questions) AS total_questions,
                    (SELECT COUNT(*) FROM answer_attempts) AS total_attempts,
                    (SELECT COUNT(*) FROM answer_attempts WHERE status = 'MASTERED') AS mastered,
                    (SELECT COUNT(*) FROM answer_attempts WHERE status = 'PARTIAL') AS partial,
                    (SELECT COUNT(*) FROM answer_attempts WHERE status = 'MISCONCEPTION') AS misconception,
                    (SELECT AVG(mastery_score) FROM concept_mastery) AS avg_mastery,
                    (SELECT COUNT(*) FROM study_attempts) AS total_study_attempts,
                    (SELECT COUNT(*) FROM study_attempts WHERE status = 'MASTERED') AS study_mastered,
                    (SELECT COUNT(*) FROM study_attempts WHERE status = 'PARTIAL') AS study_partial,
                    (SELECT COUNT(*) FROM study_attempts WHERE status = 'MISCONCEPTION') AS study_misconception,
                    (SELECT COUNT(*) FROM study_attempts WHERE repaired = 1) AS repaired_count
            """
            counters_params: tuple = ()
            weak_sql = """
                SELECT c.concept_tag, AVG(c.mastery_score) as avg_score, SUM(c.attempts_count) as total_attempts
                FROM concept_mastery c
                GROUP BY c.concept_tag
                ORDER BY avg_score ASC
                LIMIT 6
            """
            weak_params: tuple = ()
        else:
            counters_sql = """
                SELECT
                    (SELECT COUNT(*) FROM sessions s WHERE s.owner_id = ?) AS total_sessions,
                    (SELECT COUNT(*) FROM documents d JOIN sessions s ON s.id = d.session_id WHERE s.owner_id = ?) AS total_documents,
                    (SELECT COUNT(*) FROM viva_questions q JOIN sessions s ON s.id = q.session_id WHERE s.owner_id = ?) AS total_questions,
                    (SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ?) AS total_attempts,
                    (SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'MASTERED') AS mastered,
                    (SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'PARTIAL') AS partial,
                    (SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'MISCONCEPTION') AS misconception,
                    (SELECT AVG(c.mastery_score) FROM concept_mastery c JOIN sessions s ON s.id = c.session_id WHERE s.owner_id = ?) AS avg_mastery,
                    (SELECT COUNT(*) FROM study_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ?) AS total_study_attempts,
                    (SELECT COUNT(*) FROM study_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'MASTERED') AS study_mastered,
                    (SELECT COUNT(*) FROM study_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'PARTIAL') AS study_partial,
                    (SELECT COUNT(*) FROM study_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'MISCONCEPTION') AS study_misconception,
                    (SELECT COUNT(*) FROM study_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.repaired = 1) AS repaired_count
            """
            counters_params = (owner_id,) * 13
            weak_sql = """
                SELECT c.concept_tag, AVG(c.mastery_score) as avg_score, SUM(c.attempts_count) as total_attempts
                FROM concept_mastery c
                JOIN sessions s ON s.id = c.session_id
                WHERE s.owner_id = ?
                GROUP BY c.concept_tag
                ORDER BY avg_score ASC
                LIMIT 6
            """
            weak_params = (owner_id,)

        with self.connect() as conn:
            counters = conn.execute(counters_sql, counters_params).fetchone()
            weak_rows = conn.execute(weak_sql, weak_params).fetchall()

        return {
            "total_sessions": counters["total_sessions"],
            "total_documents": counters["total_documents"],
            "total_questions": counters["total_questions"],
            "total_attempts": counters["total_attempts"],
            "total_study_attempts": counters["total_study_attempts"],
            "repaired_misconceptions": counters["repaired_count"],
            "status_breakdown": {
                "MASTERED": counters["mastered"],
                "PARTIAL": counters["partial"],
                "MISCONCEPTION": counters["misconception"],
            },
            "study_status_breakdown": {
                "MASTERED": counters["study_mastered"],
                "PARTIAL": counters["study_partial"],
                "MISCONCEPTION": counters["study_misconception"],
            },
            "average_mastery": round(float(counters["avg_mastery"]), 1) if counters["avg_mastery"] is not None else None,
            "top_concepts": [
                {
                    "concept_tag": r["concept_tag"],
                    "avg_score": round(float(r["avg_score"]), 1),
                    "attempts": r["total_attempts"],
                }
                for r in weak_rows
            ],
        }
