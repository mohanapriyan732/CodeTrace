from fastapi import APIRouter, Depends, HTTPException, Request

from app.db import Database
from app.deps import get_answer_evaluator, get_db, get_rag_service, get_review_service, get_viva_generator
from app.schemas import (
    AnswerEvaluateRequest,
    AnswerEvaluateResponse,
    EvaluationStatus,
    HintRequest,
    HintResponse,
    Language,
    VivaGenerateRequest,
    VivaQuestionResponse,
)
from app.services.answer_evaluator import AnswerEvaluatorService
from app.services.gemini_client import GeminiServiceError
from app.services.rag_service import RAGService
from app.services.review_service import SpacedRepetitionService
from app.services.security import enforce_rate_limit, get_owner_id
from app.services.viva_generator import VivaGeneratorService

router = APIRouter(prefix="/api/sessions", tags=["viva"])


@router.post(
    "/{session_id}/viva/generate",
    response_model=VivaQuestionResponse,
    status_code=201,
    dependencies=[Depends(enforce_rate_limit)],
)
def generate_viva_question(
    session_id: str,
    request: Request,
    payload: VivaGenerateRequest = VivaGenerateRequest(),
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    generator: VivaGeneratorService = Depends(get_viva_generator),
):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    review = None
    if payload.review_id:
        review = db.get_spaced_review(payload.review_id)
        if not review or review["session_id"] != session_id:
            raise HTTPException(status_code=404, detail="Review not found in this session.")
        if review["status"] != "active":
            raise HTTPException(status_code=409, detail="This review has already been mastered.")

    latest_code = db.get_latest_code(session_id)
    if not latest_code:
        raise HTTPException(status_code=400, detail="Please submit your programming code before generating a viva question.")

    code_id, prog_lang, code_text, _, _ = latest_code
    chunks, chunk_embeddings, provider = db.get_session_chunks(session_id)
    weak_concepts = db.get_weak_concepts(session_id)
    focus_concept = payload.focus_concept or (review["concept_tag"] if review else None)

    retrieval_query = f"{session.assignment} {' '.join(weak_concepts[:3])} {focus_concept or ''}\n{code_text[:1500]}"
    retrieved_chunks = rag.retrieve(
        query=retrieval_query,
        chunks=chunks,
        chunk_embeddings=chunk_embeddings,
        embedding_provider=provider,
        top_k=4,
    )

    target_language = payload.language or session.feedback_language
    recent_questions = [
        (q.target_line, q.concept_tag, q.question) for q in db.list_questions(session_id)[:5]
    ]

    try:
        output, line_code, citation, prioritized_weak = generator.generate_question(
            assignment=session.assignment,
            programming_language=prog_lang,
            code=code_text,
            retrieved_chunks=retrieved_chunks,
            weak_concepts=weak_concepts,
            language=target_language,
            focus_concept=focus_concept,
            recent_questions=recent_questions,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return db.save_question(
        session_id=session_id,
        code_id=code_id,
        target_line=output.target_line,
        target_line_code=line_code,
        concept_tag=output.concept_tag,
        question=output.question,
        expected_reasoning_points=output.expected_reasoning_points,
        citation=citation,
        language=target_language,
        prioritized_weak_concept=prioritized_weak,
        review_id=payload.review_id,
    )


@router.post(
    "/{session_id}/viva/evaluate",
    response_model=AnswerEvaluateResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def evaluate_viva_answer(
    session_id: str,
    payload: AnswerEvaluateRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    evaluator: AnswerEvaluatorService = Depends(get_answer_evaluator),
    reviews: SpacedRepetitionService = Depends(get_review_service),
):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    q = db.get_question(payload.question_id)
    if not q or q["session_id"] != session_id:
        raise HTTPException(status_code=404, detail="Viva question not found in this session.")
    latest_code = db.get_latest_code(session_id)
    if latest_code and q["code_id"] != latest_code[0]:
        raise HTTPException(
            status_code=409,
            detail="This viva question references an older code submission. Submit the current code and generate a new question.",
        )

    chunks, chunk_embeddings, provider = db.get_session_chunks(session_id)
    retrieval_query = f"{q['concept_tag']} {q['question']} {q['target_line_code']} {payload.student_answer[:500]}"
    retrieved_chunks = rag.retrieve(
        query=retrieval_query,
        chunks=chunks,
        chunk_embeddings=chunk_embeddings,
        embedding_provider=provider,
        top_k=4,
    )

    target_language = payload.language or Language(q["language"])

    try:
        result, score_delta, citation, evidence = evaluator.evaluate_answer(
            question=q["question"],
            target_line=q["target_line"],
            target_line_code=q["target_line_code"],
            concept_tag=q["concept_tag"],
            expected_reasoning_points=q["expected_reasoning_points"],
            student_answer=payload.student_answer,
            retrieved_chunks=retrieved_chunks,
            language=target_language,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    attempt_id, updated_score, created_at = db.record_attempt_and_update_mastery(
        question_id=payload.question_id,
        session_id=session_id,
        concept_tag=q["concept_tag"],
        student_answer=payload.student_answer,
        status=result.status,
        score_delta=score_delta,
        feedback=result.feedback,
        reasoning_checks=result.reasoning_checks,
        citation=citation,
        socratic_hint=result.socratic_hint,
        misconception_summary=result.misconception_summary,
        evidence=evidence.model_dump(),
    )

    review_outcome = None
    passed = result.status == EvaluationStatus.MASTERED and updated_score >= 70
    if q.get("review_id"):
        review_outcome = reviews.complete_review(
            q["review_id"],
            passed=passed,
            score=updated_score,
            last_status=result.status.value,
            question_id=payload.question_id,
        )
    elif result.status == EvaluationStatus.MISCONCEPTION or updated_score < 70:
        question_citation = q["citation"]
        reviews.enroll_weak_concept(
            session_id=session_id,
            concept_tag=q["concept_tag"],
            topic_id=None,
            topic_title=q["concept_tag"],
            material_id=question_citation.document_id,
            material_title=question_citation.document_name,
            origin="viva",
            last_score=updated_score,
            last_status=result.status.value,
        )

    return AnswerEvaluateResponse(
        attempt_id=attempt_id,
        question_id=payload.question_id,
        session_id=session_id,
        status=result.status,
        score_delta=score_delta,
        concept_tag=q["concept_tag"],
        updated_mastery_score=updated_score,
        feedback=result.feedback,
        reasoning_checks=result.reasoning_checks,
        citation=citation,
        socratic_hint=result.socratic_hint,
        misconception_summary=result.misconception_summary,
        evidence=evidence,
        review_outcome=review_outcome,
        created_at=created_at,
    )


@router.post(
    "/{session_id}/viva/hint",
    response_model=HintResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def get_viva_hint(
    session_id: str,
    payload: HintRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    evaluator: AnswerEvaluatorService = Depends(get_answer_evaluator),
):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    q = db.get_question(payload.question_id)
    if not q or q["session_id"] != session_id:
        raise HTTPException(status_code=404, detail="Viva question not found in this session.")
    latest_code = db.get_latest_code(session_id)
    if latest_code and q["code_id"] != latest_code[0]:
        raise HTTPException(
            status_code=409,
            detail="This hint references an older code submission. Submit the current code and generate a new question.",
        )

    chunks, chunk_embeddings, provider = db.get_session_chunks(session_id)
    retrieved_chunks = rag.retrieve(
        query=f"{q['concept_tag']} {q['question']} {q['target_line_code']}",
        chunks=chunks,
        chunk_embeddings=chunk_embeddings,
        embedding_provider=provider,
        top_k=3,
    )
    target_language = payload.language or Language(q["language"])

    try:
        hint_text, citation = evaluator.generate_hint(
            question=q["question"],
            target_line=q["target_line"],
            target_line_code=q["target_line_code"],
            concept_tag=q["concept_tag"],
            student_answer=payload.student_answer,
            retrieved_chunks=retrieved_chunks,
            language=target_language,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return HintResponse(
        question_id=payload.question_id,
        socratic_hint=hint_text,
        citation=citation,
        language=target_language,
    )
