import logging
import threading
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.db import Database, normalize_concept_tag
from app.deps import get_db, get_rag_service, get_review_service, get_study_evaluator, get_study_generator, get_topic_service
from app.schemas import (
    Difficulty,
    EvaluationStatus,
    ExtractedPage,
    Language,
    ReceiptConcept,
    ReviewItemResponse,
    StudyAskRequest,
    StudyAskResponse,
    StudyEvaluateRequest,
    StudyEvaluateResponse,
    StudyGenerateRequest,
    StudyQuestionResponse,
    StudyQuestionType,
    StudyRepairRequest,
    StudyTopicsResponse,
    TopicResponse,
    TopicUpdateRequest,
    UnderstandingReceiptResponse,
)
from app.services.gemini_client import GeminiServiceError
from app.services.rag_service import RAGService
from app.services.review_service import SpacedRepetitionService
from app.services.security import enforce_rate_limit, get_owner_id
from app.services.study_evaluator import StudyEvaluatorService
from app.services.study_generator import REFUSAL_EN, REFUSAL_TA, StudyGeneratorService, StudyGroundingError
from app.services.topic_service import TopicExtractionService

router = APIRouter(prefix="/api/sessions", tags=["study"])
logger = logging.getLogger("noevanta.study")

# Topic extraction is a synchronous, paid AI call. Serialising recovery per
# session prevents two tabs/retries from launching duplicate extractions for the
# same material. The database write itself also replaces, never appends.
_topic_locks: dict[str, threading.Lock] = {}
_topic_locks_guard = threading.Lock()


def _topic_lock(session_id: str) -> threading.Lock:
    with _topic_locks_guard:
        lock = _topic_locks.get(session_id)
        if lock is None:
            lock = threading.Lock()
            _topic_locks[session_id] = lock
        return lock


MASTERY_EXPLANATION_EN = (
    "Mastery starts at 50 per concept. MASTERED adds 25, PARTIAL adds 5, MISCONCEPTION subtracts 15 (bounded 0-100). "
    "A concept below 70 is weak. Reviews progress 1 → 3 → 7 days; a failed review resets to 1 day, and a successful Stage 3 review marks it mastered."
)
MASTERY_EXPLANATION_TA = (
    "ஒவ்வொரு கருத்துக்கும் தேர்ச்சி 50-ல் தொடங்கும். MASTERED +25, PARTIAL +5, MISCONCEPTION -15 (0-100 எல்லைக்குள்). "
    "70-க்குக் குறைவான கருத்து பலவீனமானது. மீள்பயிற்சி 1 → 3 → 7 நாட்கள் என அடுத்தடுத்து திட்டமிடப்படும்; தவறு நடந்தால் மீண்டும் 1 நாள்."
)


def _owned_session(db: Database, request: Request, session_id: str):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session


def _pages_from_chunks(chunks) -> list[ExtractedPage]:
    by_page: dict[int, list[str]] = {}
    for chunk in chunks:
        by_page.setdefault(chunk.page_number, []).append(chunk.text)
    return [ExtractedPage(page_number=p, text="\n".join(parts)) for p, parts in sorted(by_page.items())]


def _mastery_map(db: Database, session_id: str) -> dict[str, int]:
    return {m.concept_tag: m.mastery_score for m in db.get_mastery(session_id)}


def _topics_response(db: Database, session_id: str, note: str | None = None) -> StudyTopicsResponse:
    mastery = _mastery_map(db, session_id)
    topics = []
    for t in db.list_topics(session_id):
        concepts = t.get("concepts") or []
        score = mastery.get(normalize_concept_tag(concepts[0])) if concepts else None
        topics.append(TopicResponse(**t, mastery_score=score))
    documents = db.list_documents(session_id)
    if not documents:
        topic_status = "no_material"
    elif not topics:
        topic_status = "missing"
    else:
        topic_status = "ready"
    return StudyTopicsResponse(
        session_id=session_id,
        topics=topics,
        documents=documents,
        note=note,
        topic_status=topic_status,
    )


def _recommend_difficulty(
    db: Database,
    session_id: str,
    concept: str | None,
    requested: Difficulty | None,
    language: Language,
) -> tuple[Difficulty, str]:
    if requested:
        reason = (
            f"நீங்கள் {requested.value} நிலையைத் தேர்ந்தெடுத்தீர்கள்."
            if language == Language.TA
            else f"You selected {requested.value} difficulty."
        )
        return requested, reason

    mastery = next(
        (m for m in db.get_mastery(session_id) if m.concept_tag == normalize_concept_tag(concept or "")),
        None,
    )
    if not mastery:
        reason = (
            "இந்தக் கருத்துக்கு முந்தைய முயற்சிகள் இல்லை; எனவே இடைநிலைக் கேள்வியில் தொடங்குகிறோம்."
            if language == Language.TA
            else "No prior attempts on this concept, so we start at intermediate difficulty."
        )
        return Difficulty.INTERMEDIATE, reason
    if mastery.misconception_count >= 2 or mastery.mastery_score < 45:
        reason = (
            f"தேர்ச்சி {mastery.mastery_score}, தவறுகள் {mastery.misconception_count}: அடிப்படைக் கேள்விக்குத் திரும்புகிறோம்."
            if language == Language.TA
            else f"Mastery is {mastery.mastery_score} with {mastery.misconception_count} misconception(s), so this stays foundational."
        )
        return Difficulty.BEGINNER, reason
    if mastery.mastery_score >= 80 and mastery.last_status and mastery.last_status.value == "MASTERED":
        reason = (
            f"தேர்ச்சி {mastery.mastery_score}: புதிய சூழலுக்கு மாற்றிப் பயன்படுத்தும் கேள்வி."
            if language == Language.TA
            else f"Mastery is {mastery.mastery_score}, so this question asks you to apply the idea in a new situation."
        )
        return Difficulty.ADVANCED, reason
    reason = (
        f"தேர்ச்சி {mastery.mastery_score}: காரணத்தை விளக்கும் நடுத்தரக் கேள்வி."
        if language == Language.TA
        else f"Mastery is {mastery.mastery_score}, so this question asks for a causal explanation."
    )
    return Difficulty.INTERMEDIATE, reason


@router.get("/{session_id}/study/topics", response_model=StudyTopicsResponse)
def list_study_topics(session_id: str, request: Request, db: Database = Depends(get_db)):
    _owned_session(db, request, session_id)
    note = None
    if not db.list_documents(session_id):
        note = "Upload a PDF or paste text to begin Study Mode."
    elif not db.list_topics(session_id):
        note = "Material is indexed, but its topic map has not been generated yet. Retry topic extraction."
    return _topics_response(db, session_id, note=note)


@router.post("/{session_id}/study/topics/refresh", response_model=StudyTopicsResponse)
def refresh_topics(
    session_id: str,
    request: Request,
    document_id: str | None = Query(default=None),
    force: bool = Query(default=False),
    db: Database = Depends(get_db),
    topics_service: TopicExtractionService = Depends(get_topic_service),
):
    session = _owned_session(db, request, session_id)
    # Serialise topic extraction per session so concurrent requests (two tabs,
    # refresh + auto-recovery) do not run duplicate extractions of the same
    # material. The DB write replaces (never appends) the topic map.
    with _topic_lock(session_id):
        docs = db.list_documents(session_id)
        if not docs:
            raise HTTPException(status_code=400, detail="Upload study material first.")
        targets = [d for d in docs if (document_id is None or d["id"] == document_id)]
        if not targets:
            raise HTTPException(status_code=404, detail="Document not found in this session.")
        if not force and document_id is None and db.list_topics(session_id):
            # Recovery path: the material already has a topic map.
            return _topics_response(db, session_id)

        chunks, _, _ = db.get_session_chunks(session_id)
        for doc in targets:
            doc_chunks = [c for c in chunks if c.document_id == doc["id"]]
            if not doc_chunks:
                continue
            pages = _pages_from_chunks(doc_chunks)
            try:
                extracted = topics_service.extract_topics(doc["filename"], pages, session.feedback_language)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            except Exception as exc:  # noqa: BLE001 - surfaced to the client
                logger.exception("Topic extraction failed for document %s", doc["id"])
                raise HTTPException(
                    status_code=502,
                    detail="Topic extraction failed. Your material is saved; please retry.",
                ) from exc
            if not extracted.get("topics"):
                raise HTTPException(
                    status_code=502,
                    detail="No topics could be extracted. Your material is saved; please retry.",
                )
            db.save_topics(
                session_id=session_id,
                document_id=doc["id"],
                document_title=doc["filename"],
                subject=extracted["subject"],
                topics=extracted["topics"],
                source=extracted["source"],
                confidence=extracted["confidence"],
            )
    return _topics_response(db, session_id)


@router.patch("/{session_id}/study/topics/{topic_id}", response_model=TopicResponse)
def update_topic(
    session_id: str,
    topic_id: str,
    payload: TopicUpdateRequest,
    request: Request,
    db: Database = Depends(get_db),
):
    _owned_session(db, request, session_id)
    updated = db.update_topic(
        session_id,
        topic_id,
        title=payload.title,
        summary=payload.summary,
        concepts=payload.concepts,
        subject=payload.subject,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Topic not found in this session.")
    return TopicResponse(**updated)


@router.post(
    "/{session_id}/study/generate",
    response_model=StudyQuestionResponse,
    status_code=201,
    dependencies=[Depends(enforce_rate_limit)],
)
def generate_study_question(
    session_id: str,
    payload: StudyGenerateRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    generator: StudyGeneratorService = Depends(get_study_generator),
):
    session = _owned_session(db, request, session_id)
    chunks, embeddings, provider = db.get_session_chunks(session_id)
    if not chunks:
        raise HTTPException(status_code=400, detail="Upload a PDF or paste study text before generating questions.")

    review = None
    if payload.review_id:
        review = db.get_spaced_review(payload.review_id)
        if not review or review["session_id"] != session_id:
            raise HTTPException(status_code=404, detail="Review not found in this session.")
        if review["status"] != "active":
            raise HTTPException(status_code=409, detail="This review has already been mastered.")

    topic = None
    if payload.topic_id:
        topic = db.get_topic(session_id, payload.topic_id)
        if not topic:
            raise HTTPException(status_code=404, detail="Topic not found in this session.")
    elif review and review["topic_id"]:
        topic = db.get_topic(session_id, review["topic_id"])

    weak = db.get_weak_concepts(session_id)
    concept = payload.concept or (review["concept_tag"] if review else None)
    if payload.focus_weak and weak and not concept:
        concept = weak[0]
    if not concept and topic and topic.get("concepts"):
        concept = topic["concepts"][0]
    if not concept and weak:
        concept = weak[0]

    query_parts = [
        session.subject,
        session.assignment,
        topic["title"] if topic else "",
        topic["summary"] if topic else "",
        " ".join(topic.get("concepts") or []) if topic else "",
        concept or "",
        " ".join(weak[:3]),
    ]
    retrieved = rag.retrieve(
        query="\n".join(p for p in query_parts if p),
        chunks=chunks,
        chunk_embeddings=embeddings,
        embedding_provider=provider,
        top_k=5,
    )
    relevant = [c for c in retrieved if c.score >= 0.16]
    if not relevant:
        raise HTTPException(
            status_code=409,
            detail="No part of your uploaded material matches this topic closely enough. Try another topic or upload more material.",
        )

    difficulty, difficulty_reason = _recommend_difficulty(
        db, session_id, concept, payload.difficulty, payload.language or session.feedback_language
    )
    language = payload.language or session.feedback_language
    recent = db.get_recent_study_questions(session_id, concept, limit=5)
    review_question_type = payload.question_type
    if review and not review_question_type:
        review_question_type = {
            1: StudyQuestionType.WHY,
            2: StudyQuestionType.APPLY,
            3: StudyQuestionType.PREDICT,
        }.get(int(review["stage"]), StudyQuestionType.WHY)

    try:
        output, citation, source = generator.generate_question(
            subject=session.subject,
            assignment=session.assignment,
            topic_title=topic["title"] if topic else (concept or session.assignment),
            topic_summary=topic["summary"] if topic else "",
            concepts=(topic.get("concepts") if topic else []) or ([concept] if concept else []),
            retrieved_chunks=relevant,
            weak_concepts=weak,
            language=language,
            question_type=review_question_type,
            difficulty=difficulty,
            difficulty_reason=difficulty_reason,
            recent_questions=recent,
            focus_concept=concept,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except StudyGroundingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not citation.verified:
        raise HTTPException(status_code=422, detail="The AI could not verify a source quote for this question.")

    rubric = {
        "required_points": output.required_points or output.expected_reasoning_points,
        "acceptable_alternatives": output.acceptable_alternatives,
        "common_misconceptions": output.common_misconceptions,
        "topic_title": topic["title"] if topic else (concept or session.assignment),
    }
    valid_types = {t.value for t in StudyQuestionType}
    question_type_value = (output.question_type or "").strip().lower()
    if question_type_value not in valid_types:
        question_type_value = review_question_type.value if review_question_type else "explain"
    difficulty_value = (output.difficulty or "").strip().lower()
    if difficulty_value not in {d.value for d in Difficulty}:
        difficulty_value = difficulty.value
    return db.save_study_question(
        session_id=session_id,
        topic_id=topic["topic_id"] if topic else None,
        concept_tag=output.concept_tag,
        question=output.question,
        question_type=question_type_value,
        difficulty=difficulty_value,
        expected_reasoning_points=output.expected_reasoning_points,
        rubric=rubric,
        citation=citation,
        language=language,
        difficulty_reason=difficulty_reason,
        generation_source=source,
        review_id=payload.review_id,
    )


@router.post(
    "/{session_id}/study/evaluate",
    response_model=StudyEvaluateResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def evaluate_study_answer(
    session_id: str,
    payload: StudyEvaluateRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    evaluator: StudyEvaluatorService = Depends(get_study_evaluator),
    reviews: SpacedRepetitionService = Depends(get_review_service),
):
    session = _owned_session(db, request, session_id)
    question = db.get_study_question(payload.question_id)
    if not question or question["session_id"] != session_id:
        raise HTTPException(status_code=404, detail="Study question not found in this session.")

    chunks, embeddings, provider = db.get_session_chunks(session_id)
    retrieved = rag.retrieve(
        query=f"{question['concept_tag']} {question['question']} {payload.student_answer[:500]}",
        chunks=chunks,
        chunk_embeddings=embeddings,
        embedding_provider=provider,
        top_k=5,
    )
    language = payload.language or Language(question["language"])

    try:
        result, score_delta, citation, evidence, quality = evaluator.evaluate_answer(
            question=question["question"],
            topic_title=(question.get("rubric") or {}).get("topic_title", question["concept_tag"]),
            concept_tag=question["concept_tag"],
            expected_reasoning_points=question["expected_reasoning_points"],
            rubric=question.get("rubric") or {},
            student_answer=payload.student_answer,
            retrieved_chunks=retrieved,
            language=language,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    attempt_id, score, created_at, repaired = db.record_study_attempt(
        question_id=payload.question_id,
        session_id=session_id,
        concept_tag=question["concept_tag"],
        student_answer=payload.student_answer,
        status=result.status,
        score_delta=score_delta,
        feedback=result.feedback,
        reasoning_checks=result.reasoning_checks,
        citation=citation,
        socratic_hint=result.socratic_hint,
        misconception_summary=result.misconception_summary,
        reasoning_quality=quality,
        correct_points=result.correct_points,
        missing_points=result.missing_points,
        incorrect_claims=result.incorrect_claims,
        evidence=evidence.model_dump(),
        repair_of_attempt_id=payload.repair_of_attempt_id,
    )

    # Review lifecycle is authoritative on the server. A review advances only on a
    # MASTERED answer that also clears the existing mastery threshold (70).
    review_outcome = None
    passed = result.status == EvaluationStatus.MASTERED and score >= 70
    if question.get("review_id"):
        review_outcome = reviews.complete_review(
            question["review_id"],
            passed=passed,
            score=score,
            last_status=result.status.value,
            question_id=payload.question_id,
        )
    elif result.status == EvaluationStatus.MISCONCEPTION or score < 70:
        topic = db.get_topic(session_id, question["topic_id"]) if question.get("topic_id") else None
        question_citation = question["citation"]
        reviews.enroll_weak_concept(
            session_id=session_id,
            concept_tag=question["concept_tag"],
            topic_id=question.get("topic_id"),
            topic_title=topic["title"] if topic else question["concept_tag"],
            material_id=question_citation.document_id,
            material_title=question_citation.document_name,
            origin="study",
            last_score=score,
            last_status=result.status.value,
        )

    return StudyEvaluateResponse(
        attempt_id=attempt_id,
        question_id=payload.question_id,
        session_id=session_id,
        status=result.status,
        score_delta=score_delta,
        concept_tag=question["concept_tag"],
        updated_mastery_score=score,
        feedback=result.feedback,
        reasoning_quality=quality,
        correct_points=result.correct_points,
        missing_points=result.missing_points,
        incorrect_claims=result.incorrect_claims,
        reasoning_checks=result.reasoning_checks,
        citation=citation,
        socratic_hint=result.socratic_hint,
        misconception_summary=result.misconception_summary,
        evidence=evidence,
        repair_question=None,
        repaired=repaired,
        review_outcome=review_outcome,
        created_at=created_at,
    )


@router.post(
    "/{session_id}/study/repair",
    response_model=StudyQuestionResponse,
    status_code=201,
    dependencies=[Depends(enforce_rate_limit)],
)
def create_repair_question(
    session_id: str,
    payload: StudyRepairRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    generator: StudyGeneratorService = Depends(get_study_generator),
):
    session = _owned_session(db, request, session_id)
    attempt = db.get_study_attempt(payload.attempt_id, session_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found in this session.")
    original = db.get_study_question(attempt["question_id"])
    if not original:
        raise HTTPException(status_code=404, detail="Original question no longer exists.")

    chunks, embeddings, provider = db.get_session_chunks(session_id)
    if not chunks:
        raise HTTPException(status_code=400, detail="Study material is no longer available for this session.")
    retrieved = rag.retrieve(
        query=f"{original['concept_tag']} {original['question']} {' '.join(attempt['missing_points'][:3])}",
        chunks=chunks,
        chunk_embeddings=embeddings,
        embedding_provider=provider,
        top_k=4,
    )
    relevant = [c for c in retrieved if c.score >= 0.16] or retrieved[:2]
    if not relevant:
        raise HTTPException(status_code=409, detail="No relevant material found for the repair question.")

    language = payload.language or Language(original["language"])
    try:
        output, citation = generator.generate_repair_question(
            original_question=original["question"],
            student_answer=attempt["student_answer"],
            missing_points=attempt["missing_points"],
            incorrect_claims=attempt["incorrect_claims"],
            misconception_summary=attempt["misconception_summary"],
            concept_tag=original["concept_tag"],
            topic_title=original["concept_tag"],
            retrieved_chunks=relevant,
            language=language,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except StudyGroundingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return db.save_study_question(
        session_id=session_id,
        topic_id=original["topic_id"],
        concept_tag=output.concept_tag,
        question=output.question,
        question_type=StudyQuestionType.REPAIR.value,
        difficulty=Difficulty.BEGINNER.value,
        expected_reasoning_points=output.expected_reasoning_points,
        rubric={"required_points": output.expected_reasoning_points, "repair": True},
        citation=citation,
        language=language,
        difficulty_reason="Repair loop: this follow-up targets the exact missing reasoning.",
        generation_source="ai",
        parent_attempt_id=payload.attempt_id,
    )


@router.post(
    "/{session_id}/study/ask",
    response_model=StudyAskResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def ask_study_material(
    session_id: str,
    payload: StudyAskRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    generator: StudyGeneratorService = Depends(get_study_generator),
):
    session = _owned_session(db, request, session_id)
    language = payload.language or session.feedback_language
    chunks, embeddings, provider = db.get_session_chunks(session_id)
    if not chunks:
        refusal = REFUSAL_TA if language == Language.TA else REFUSAL_EN
        return StudyAskResponse(
            refused=True,
            answer=refusal,
            citations=[],
            reason="No study material has been uploaded for this session.",
            evidence_coverage="INSUFFICIENT EVIDENCE",
            retrieved_count=0,
        )
    retrieved = rag.retrieve(
        query=payload.question,
        chunks=chunks,
        chunk_embeddings=embeddings,
        embedding_provider=provider,
        top_k=6,
    )
    try:
        refused, answer, citations, reason, coverage, count = generator.answer_from_material(
            question=payload.question,
            retrieved_chunks=retrieved,
            language=language,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return StudyAskResponse(
        refused=refused,
        answer=answer,
        citations=citations,
        reason=reason,
        evidence_coverage=coverage,
        retrieved_count=count,
    )


@router.get("/{session_id}/study/reviews")
def list_reviews(session_id: str, request: Request, db: Database = Depends(get_db)):
    session = _owned_session(db, request, session_id)
    items: list[ReviewItemResponse] = db.get_review_items(session_id)
    weak = db.get_weak_concepts(session_id)
    return {
        "session_id": session_id,
        "items": items,
        "weak_concepts": weak,
        "due_count": sum(1 for i in items if i.due),
        "mastery_explanation": MASTERY_EXPLANATION_TA if session.feedback_language == Language.TA else MASTERY_EXPLANATION_EN,
    }


@router.get("/{session_id}/study/receipt", response_model=UnderstandingReceiptResponse)
def understanding_receipt(
    session_id: str,
    request: Request,
    language: Language | None = Query(default=None),
    db: Database = Depends(get_db),
):
    session = _owned_session(db, request, session_id)
    lang = language or session.feedback_language
    study_attempts = db.list_study_attempts(session_id)
    viva_attempts = db.list_attempts(session_id)
    mastery = db.get_mastery(session_id)

    concepts: list[ReceiptConcept] = []
    verified_total = 0
    for m in mastery:
        sources = []
        seen: set[str] = set()
        latest_correct: list[str] = []
        latest_missing: list[str] = []
        for attempt in study_attempts:
            if attempt["concept_tag"] != m.concept_tag:
                continue
            if not latest_correct and not latest_missing:
                latest_correct = attempt["correct_points"][:5]
                latest_missing = attempt["missing_points"][:5]
            citation = attempt.get("citation")
            if citation and citation.verified and citation.chunk_id not in seen:
                seen.add(citation.chunk_id)
                sources.append(citation)
        verified_total += len(sources)
        concepts.append(
            ReceiptConcept(
                concept_tag=m.concept_tag,
                mastery_score=m.mastery_score,
                attempts_count=m.attempts_count,
                last_status=m.last_status,
                verified_sources=sources[:3],
                correct_points=latest_correct,
                missing_points=latest_missing,
            )
        )

    strengths = [c.concept_tag for c in concepts if c.mastery_score >= 70]
    weak = [c.concept_tag for c in concepts if c.mastery_score < 70]
    actions: list[str] = []
    due = [i for i in db.get_review_items(session_id) if i.due]
    if lang == Language.TA:
        actions.extend(f"'{i.concept_tag}' இன்று மீள்பயிற்சி செய்யவும் (இடைவெளி மீள்பயிற்சி)." for i in due[:3])
        actions.extend(f"'{c}' பலவீனமான கருத்தைப் பயிற்சி செய்யவும்." for c in weak[:3])
        if not actions:
            actions.append("ஒரு தலைப்பைத் தேர்ந்தெடுத்து புதிய கேள்வியைத் தொடங்கவும்.")
    else:
        actions.extend(f"Review '{i.concept_tag}' today (spaced repetition)." for i in due[:3])
        actions.extend(f"Practise the weak concept '{c}'." for c in weak[:3])
        if not actions:
            actions.append("Pick a topic and generate a new question to keep building mastery.")

    return UnderstandingReceiptResponse(
        session_id=session_id,
        subject=session.subject,
        assignment=session.assignment,
        generated_at=datetime.now(UTC),
        total_study_attempts=len(study_attempts),
        total_viva_attempts=len(viva_attempts),
        concepts=concepts,
        strengths=strengths,
        weak_concepts=weak,
        recommended_actions=actions,
        verified_citation_count=verified_total,
    )
