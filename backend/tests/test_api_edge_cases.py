import pymupdf
from fastapi.testclient import TestClient

from app.db import Database
from app.deps import get_answer_evaluator, get_db, get_rag_service, get_viva_generator
from app.main import create_app
from app.schemas import (
    EvaluationStatus,
    LLMEvaluationOutput,
    LLMReasoningCheck,
    LLMVivaQuestionOutput,
)
from app.services.answer_evaluator import AnswerEvaluatorService
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService
from app.services.security import SlidingWindowRateLimiter
from app.services.viva_generator import VivaGeneratorService


def _tamil_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    p = doc.new_page()
    p.insert_text(
        (72, 72),
        "Binary search uses low + (high - low) // 2 to avoid integer overflow and runs in O(log n) time.",
        fontsize=11,
    )
    data = doc.tobytes()
    doc.close()
    return data


class TamilFakeGemini:
    def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
        if response_schema is LLMVivaQuestionOutput:
            return LLMVivaQuestionOutput(
                target_line=2,
                concept_tag="midpoint-calculation",
                question="வரி 2 இல் `mid` கணக்கீடு எவ்வாறு integer overflow-ஐ தவிர்க்கிறது?",
                expected_reasoning_points=["`high - low` எல்லைக்குள் இருக்கும்"],
                cited_chunk_id=None,
                cited_page_number=None,
                source_quote="",
                covered_in_notes=True,
            )
        return LLMEvaluationOutput(
            status=EvaluationStatus.PARTIAL,
            feedback="நல்ல முயற்சி; `high - low` ஏன் சிறியதாக இருக்கும் என்பதைக் குறிப்பிடவும்.",
            reasoning_checks=[
                LLMReasoningCheck(point="Overflow safety", met=False, evidence="Needs subtraction rationale.")
            ],
            cited_chunk_id=None,
            cited_page_number=None,
            source_quote="",
            socratic_hint="`low` மற்றும் `high` மிகப் பெரிய எண்களாக இருந்தால் `(low + high)` என்ன ஆகும்?",
        )


def test_missing_api_key_and_invalid_pdf_and_tamil_api(tmp_path):
    db = Database(db_path=str(tmp_path / "edge.db"))
    rag = RAGService(gemini_client=GeminiClient(api_key=""))

    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_rag_service] = lambda: rag
    app.dependency_overrides[get_viva_generator] = lambda: VivaGeneratorService(gemini_client=GeminiClient(api_key=""))
    client = TestClient(app)

    sess = client.post(
        "/api/sessions",
        json={
            "subject": "DSA",
            "assignment": "Binary Search",
            "programming_language": "python",
            "feedback_language": "ta",
        },
    )
    assert sess.status_code == 201
    sid = sess.json()["id"]

    # Invalid file upload rejected
    bad_upload = client.post(
        f"/api/sessions/{sid}/documents",
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert bad_upload.status_code == 400

    # Valid PDF upload
    good_upload = client.post(
        f"/api/sessions/{sid}/documents",
        files={"file": ("notes.pdf", _tamil_pdf_bytes(), "application/pdf")},
    )
    assert good_upload.status_code == 201

    # Submit code
    client.post(f"/api/sessions/{sid}/code", json={"code": "low = 0\nmid = low + (high - low) // 2"})

    # Missing API key returns 503 cleanly
    no_key_q = client.post(f"/api/sessions/{sid}/viva/generate", json={})
    assert no_key_q.status_code == 503
    assert "GEMINI_API_KEY" in no_key_q.json()["detail"]

    # Switch to Tamil mock and verify Tamil question + PARTIAL (+5) evaluation
    ta_gemini = TamilFakeGemini()
    app.dependency_overrides[get_viva_generator] = lambda: VivaGeneratorService(gemini_client=ta_gemini)
    app.dependency_overrides[get_answer_evaluator] = lambda: AnswerEvaluatorService(gemini_client=ta_gemini)

    q_ta = client.post(f"/api/sessions/{sid}/viva/generate", json={"language": "ta"})
    assert q_ta.status_code == 201
    assert "வரி 2" in q_ta.json()["question"]

    eval_ta = client.post(
        f"/api/sessions/{sid}/viva/evaluate",
        json={
            "question_id": q_ta.json()["question_id"],
            "student_answer": "இது நடுப்புள்ளியைக் கண்டுபிடிக்கிறது.",
            "language": "ta",
        },
    )
    assert eval_ta.status_code == 200
    assert eval_ta.json()["status"] == "PARTIAL"
    assert eval_ta.json()["score_delta"] == 5
    assert eval_ta.json()["updated_mastery_score"] == 55
    assert eval_ta.json()["socratic_hint"] is not None


def test_rate_limiter_blocks_burst():
    from fastapi import HTTPException
    import pytest

    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    limiter.check("127.0.0.1")
    limiter.check("127.0.0.1")
    with pytest.raises(HTTPException) as exc:
        limiter.check("127.0.0.1")
    assert exc.value.status_code == 429
