from datetime import UTC, datetime

from app.db import Database
from app.schemas import (
    EvaluationStatus,
    Language,
    LLMReasoningCheck,
    VerifiedCitation,
)
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService
from app.services.review_service import SpacedRepetitionService
from app.services.storage_service import LocalStorage, material_storage_key


MATERIAL = (
    "Photosynthesis converts light energy into chemical energy. "
    "Chlorophyll absorbs red and blue light in the chloroplast. "
    "The Calvin cycle uses ATP and NADPH to fix carbon dioxide into glucose."
)


def test_sqlite_and_storage_survive_process_restart_simulation(tmp_path):
    db_path = tmp_path / "persistent.db"
    upload_root = tmp_path / "uploads"
    storage = LocalStorage(str(upload_root))
    rag = RAGService(gemini_client=GeminiClient(api_key=""))

    db = Database(db_path=str(db_path))
    session = db.create_session("Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner-1")
    doc_id, pages, chunks, embeddings, provider = rag.process_text("biology_notes.txt", MATERIAL)
    storage_key = material_storage_key("owner-1", doc_id, "biology_notes.txt")
    storage.put(storage_key, MATERIAL.encode("utf-8"), "text/plain; charset=utf-8")
    db.save_document_and_chunks(
        document_id=doc_id,
        session_id=session.id,
        filename="biology_notes.txt",
        page_count=len(pages),
        chunks=chunks,
        embeddings=embeddings,
        embedding_provider=provider,
        source_type="text",
        storage_key=storage_key,
        content_type="text/plain; charset=utf-8",
        size_bytes=len(MATERIAL),
    )
    citation = VerifiedCitation(
        document_id=doc_id,
        document_name="biology_notes.txt",
        chunk_id=chunks[0].chunk_id,
        page_number=chunks[0].page_number,
        quote=chunks[0].text[:80],
        verified=True,
        covered_in_notes=True,
    )
    question = db.save_study_question(
        session_id=session.id,
        topic_id=None,
        concept_tag="photosynthesis",
        question="Why is chlorophyll important?",
        question_type="why",
        difficulty="intermediate",
        expected_reasoning_points=["absorbs light"],
        rubric={"required_points": ["absorbs light"]},
        citation=citation,
        language=Language.EN,
    )
    db.record_study_attempt(
        question_id=question.question_id,
        session_id=session.id,
        concept_tag="photosynthesis",
        student_answer="It absorbs light.",
        status=EvaluationStatus.PARTIAL,
        score_delta=5,
        feedback="Partly correct.",
        reasoning_checks=[LLMReasoningCheck(point="light", met=True, evidence="stated")],
        citation=citation,
        socratic_hint="Which wavelengths?",
        misconception_summary=None,
        reasoning_quality="developing",
        correct_points=["absorbs light"],
        missing_points=["wavelengths"],
        incorrect_claims=[],
        evidence=None,
    )
    review = SpacedRepetitionService(db).enroll_weak_concept(
        session_id=session.id,
        concept_tag="photosynthesis",
        topic_id=None,
        topic_title="Photosynthesis",
        material_id=doc_id,
        material_title="biology_notes.txt",
        origin="study",
        last_score=55,
        last_status="PARTIAL",
        now=datetime(2026, 1, 1, tzinfo=UTC),
    )

    # Simulate a backend restart: brand-new Database and storage objects on the same paths.
    restarted_db = Database(db_path=str(db_path))
    restarted_storage = LocalStorage(str(upload_root))

    assert restarted_db.get_session(session.id, owner_id="owner-1").id == session.id
    restored_chunks, _, _ = restarted_db.get_session_chunks(session.id)
    assert restored_chunks
    assert restarted_db.get_study_question(question.question_id)["question"] == "Why is chlorophyll important?"
    assert restarted_db.get_mastery(session.id)[0].mastery_score == 55
    restored_review = restarted_db.list_spaced_reviews(owner_id="owner-1")[0]
    assert restored_review.id == review["id"]
    assert restored_review.stage == 1
    assert restarted_storage.get(storage_key).decode("utf-8") == MATERIAL

    # Recovery path: rebuild chunks/embeddings from the stored original.
    _, _, new_chunks, new_embeddings, new_provider = rag.process_text(
        "biology_notes.txt", MATERIAL + " RuBisCO fixes carbon dioxide.", document_id=doc_id
    )
    restarted_db.replace_document_chunks(doc_id, new_chunks, new_embeddings, new_provider)
    rebuilt_chunks, _, _ = restarted_db.get_session_chunks(session.id)
    assert any("RuBisCO" in chunk.text for chunk in rebuilt_chunks)
