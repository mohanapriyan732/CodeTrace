import json
import re
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

import numpy as np

from app.config import get_settings
from app.schemas import (
    AttemptHistoryItem,
    CodeSubmitResponse,
    ConceptMasteryItem,
    DocumentChunk,
    EvaluationStatus,
    Language,
    LLMReasoningCheck,
    SessionResponse,
    VerifiedCitation,
    VivaQuestionResponse,
)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def normalize_concept_tag(concept_tag: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", (concept_tag or "").strip().lower())
    normalized = normalized.strip("-")
    return (normalized or "general-concept")[:100]


class Database:
    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or get_settings().database_path
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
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
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (session_id, concept_tag),
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );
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
                row = conn.execute("SELECT * FROM sessions WHERE id = ? AND owner_id = ?", (session_id, owner_id)).fetchone()
            else:
                row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
            if not row:
                return None
            doc_count = conn.execute("SELECT COUNT(*) FROM documents WHERE session_id = ?", (session_id,)).fetchone()[0]
            code_count = conn.execute("SELECT COUNT(*) FROM code_submissions WHERE session_id = ?", (session_id,)).fetchone()[0]
        return self._row_to_session(row, doc_count, code_count)

    def list_sessions(self, owner_id: str | None = None) -> list[SessionResponse]:
        with self.connect() as conn:
            if owner_id:
                rows = conn.execute("SELECT * FROM sessions WHERE owner_id = ? ORDER BY created_at DESC", (owner_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM sessions ORDER BY created_at DESC").fetchall()
            result: list[SessionResponse] = []
            for row in rows:
                sid = row["id"]
                doc_count = conn.execute("SELECT COUNT(*) FROM documents WHERE session_id = ?", (sid,)).fetchone()[0]
                code_count = conn.execute("SELECT COUNT(*) FROM code_submissions WHERE session_id = ?", (sid,)).fetchone()[0]
                result.append(self._row_to_session(row, doc_count, code_count))
        return result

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

    def save_document_and_chunks(
        self,
        document_id: str,
        session_id: str,
        filename: str,
        page_count: int,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
        embedding_provider: str,
    ) -> None:
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (id, session_id, filename, page_count, chunk_count, embedding_provider, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (document_id, session_id, filename, page_count, len(chunks), embedding_provider, now),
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

    def list_documents(self, session_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, session_id, filename, page_count, chunk_count, embedding_provider, created_at FROM documents WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        return [dict(r) for r in rows]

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
                    prioritized_weak_concept, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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

    def list_questions(self, session_id: str) -> list[VivaQuestionResponse]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM viva_questions WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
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
        return attempt_id, new_score, datetime.fromisoformat(now)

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

    def get_dashboard_overview(self, owner_id: str | None = None) -> dict:
        with self.connect() as conn:
            if owner_id is None:
                total_sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
                total_documents = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
                total_questions = conn.execute("SELECT COUNT(*) FROM viva_questions").fetchone()[0]
                total_attempts = conn.execute("SELECT COUNT(*) FROM answer_attempts").fetchone()[0]
                mastered = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts WHERE status = 'MASTERED'"
                ).fetchone()[0]
                partial = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts WHERE status = 'PARTIAL'"
                ).fetchone()[0]
                misconception = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts WHERE status = 'MISCONCEPTION'"
                ).fetchone()[0]
                avg_row = conn.execute(
                    "SELECT AVG(mastery_score) FROM concept_mastery"
                ).fetchone()[0]
            else:
                total_sessions = conn.execute(
                    "SELECT COUNT(*) FROM sessions WHERE owner_id = ?", (owner_id,)
                ).fetchone()[0]
                total_documents = conn.execute(
                    "SELECT COUNT(*) FROM documents d JOIN sessions s ON s.id = d.session_id WHERE s.owner_id = ?",
                    (owner_id,),
                ).fetchone()[0]
                total_questions = conn.execute(
                    "SELECT COUNT(*) FROM viva_questions q JOIN sessions s ON s.id = q.session_id WHERE s.owner_id = ?",
                    (owner_id,),
                ).fetchone()[0]
                total_attempts = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ?",
                    (owner_id,),
                ).fetchone()[0]
                mastered = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'MASTERED'",
                    (owner_id,),
                ).fetchone()[0]
                partial = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'PARTIAL'",
                    (owner_id,),
                ).fetchone()[0]
                misconception = conn.execute(
                    "SELECT COUNT(*) FROM answer_attempts a JOIN sessions s ON s.id = a.session_id WHERE s.owner_id = ? AND a.status = 'MISCONCEPTION'",
                    (owner_id,),
                ).fetchone()[0]
                avg_row = conn.execute(
                    "SELECT AVG(c.mastery_score) FROM concept_mastery c JOIN sessions s ON s.id = c.session_id WHERE s.owner_id = ?",
                    (owner_id,),
                ).fetchone()[0]
            weak_rows = conn.execute(
                """
                SELECT c.concept_tag, AVG(c.mastery_score) as avg_score, SUM(c.attempts_count) as total_attempts
                FROM concept_mastery c
                JOIN sessions s ON s.id = c.session_id
                WHERE (? IS NULL OR s.owner_id = ?)
                GROUP BY concept_tag
                ORDER BY avg_score ASC
                LIMIT 6
                """,
                (owner_id, owner_id),
            ).fetchall()
        return {
            "total_sessions": total_sessions,
            "total_documents": total_documents,
            "total_questions": total_questions,
            "total_attempts": total_attempts,
            "status_breakdown": {
                "MASTERED": mastered,
                "PARTIAL": partial,
                "MISCONCEPTION": misconception,
            },
            "average_mastery": round(float(avg_row), 1) if avg_row is not None else None,
            "top_concepts": [
                {
                    "concept_tag": r["concept_tag"],
                    "avg_score": round(float(r["avg_score"]), 1),
                    "attempts": r["total_attempts"],
                }
                for r in weak_rows
            ],
        }
