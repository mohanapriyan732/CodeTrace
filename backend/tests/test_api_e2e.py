import pymupdf
from fastapi.testclient import TestClient

from app.db import Database
from app.deps import get_answer_evaluator, get_db, get_rag_service, get_viva_generator
from app.main import create_app
from app.schemas import (
    EvaluationStatus,
    LLMEvaluationOutput,
    LLMHintOutput,
    LLMReasoningCheck,
    LLMVivaQuestionOutput,
)
from app.services.answer_evaluator import AnswerEvaluatorService
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService
from app.services.viva_generator import VivaGeneratorService


def _make_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_textbox((72, 72, 540, 740), "Page 1: Arrays store elements in contiguous memory for O(1) index access.", fontsize=11)
    p2 = doc.new_page()
    p2.insert_textbox(
        (72, 72, 540, 740),
        "Page 2: Binary search requires sorted input. Updating low = mid + 1 and high = mid - 1 strictly shrinks the search range and prevents infinite loops.",
        fontsize=11,
    )
    data = doc.tobytes()
    doc.close()
    return data


class ScriptedGemini:
    def __init__(self):
        self.calls = 0

    def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
        self.calls += 1
        if response_schema is LLMVivaQuestionOutput:
            # Extract real chunk_id from prompt so citation verification succeeds genuinely
            import re

            m = re.search(r"chunk_id=([^\s|]+)\s*\|\s*page=2", user_prompt)
            cid = m.group(1) if m else None
            return LLMVivaQuestionOutput(
                target_line=9,
                concept_tag="binary-search-bounds",
                question="Why must line 9 set low = mid + 1 instead of low = mid?",
                expected_reasoning_points=[
                    "arr[mid] was already compared and is smaller than target",
                    "Keeping low = mid risks an infinite loop when low == mid",
                ],
                cited_chunk_id=cid,
                cited_page_number=2 if cid else None,
                source_quote="Updating low = mid + 1 and high = mid - 1 strictly shrinks the search range",
                covered_in_notes=True,
            )

        if response_schema is LLMHintOutput:
            return LLMHintOutput(
                socratic_hint="Suppose low=4, high=4, and arr[4] < target. What would mid equal on the next iteration if low remained mid?",
                cited_chunk_id=None,
                cited_page_number=None,
                source_quote="",
            )

        if response_schema is LLMEvaluationOutput:
            import re

            ans_match = re.search(
                r"<untrusted_student_answer>([\s\S]*?)</untrusted_student_answer>",
                user_prompt,
            )
            ans_text = ans_match.group(1) if ans_match else user_prompt
            if "never shrinks" in ans_text or "infinite loop" in ans_text:
                return LLMEvaluationOutput(
                    status=EvaluationStatus.MASTERED,
                    feedback="Exact reasoning: you identified both that mid was already checked and that low=mid can loop forever.",
                    reasoning_checks=[
                        LLMReasoningCheck(point="arr[mid] already checked", met=True, evidence="Explained mid was tested."),
                        LLMReasoningCheck(point="Infinite loop prevention", met=True, evidence="Identified infinite loop."),
                    ],
                    cited_chunk_id=None,
                    cited_page_number=None,
                    source_quote="strictly shrinks the search range",
                    socratic_hint=None,
                )
            return LLMEvaluationOutput(
                status=EvaluationStatus.MISCONCEPTION,
                feedback="Not quite: low = mid does not move past the already-checked element.",
                reasoning_checks=[
                    LLMReasoningCheck(point="Infinite loop prevention", met=False, evidence="Missed interval shrinkage."),
                ],
                cited_chunk_id=None,
                cited_page_number=None,
                source_quote="",
                socratic_hint="Test with low=0, high=0, and arr[0] < target. Does the while loop terminate if low = mid?",
                misconception_summary="Thought low = mid still advances the pointer.",
            )

        raise AssertionError(f"Unexpected schema {response_schema}")


def test_full_end_to_end_session_flow(tmp_path):
    db_file = tmp_path / "test_codetrace.db"
    test_db = Database(db_path=str(db_file))
    scripted = ScriptedGemini()
    rag = RAGService(gemini_client=GeminiClient(api_key=""))

    app = create_app()
    app.dependency_overrides[get_db] = lambda: test_db
    app.dependency_overrides[get_rag_service] = lambda: rag
    app.dependency_overrides[get_viva_generator] = lambda: VivaGeneratorService(gemini_client=scripted)
    app.dependency_overrides[get_answer_evaluator] = lambda: AnswerEvaluatorService(gemini_client=scripted)

    client = TestClient(app)

    # 1. Create session
    s_resp = client.post(
        "/api/sessions",
        json={
            "subject": "Data Structures & Algorithms",
            "assignment": "Binary Search Lab",
            "programming_language": "python",
            "feedback_language": "en",
        },
    )
    assert s_resp.status_code == 201
    session_id = s_resp.json()["id"]

    # 2. Upload PDF
    pdf_bytes = _make_pdf_bytes()
    d_resp = client.post(
        f"/api/sessions/{session_id}/documents",
        files={"file": ("dsa_notes.pdf", pdf_bytes, "application/pdf")},
    )
    assert d_resp.status_code == 201
    assert d_resp.json()["page_count"] == 2
    assert d_resp.json()["chunk_count"] >= 2

    # 3. Submit code
    code_text = """def binary_search(arr, target):
    low = 0
    high = len(arr) - 1
    while low <= high:
        mid = low + (high - low) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1"""
    c_resp = client.post(f"/api/sessions/{session_id}/code", json={"code": code_text})
    assert c_resp.status_code == 201
    assert c_resp.json()["line_count"] == 12

    # 4. Generate viva question
    q_resp = client.post(f"/api/sessions/{session_id}/viva/generate", json={})
    assert q_resp.status_code == 201
    q_data = q_resp.json()
    assert q_data["target_line"] == 9
    assert q_data["citation"]["verified"] is True
    assert q_data["citation"]["page_number"] == 2
    question_id = q_data["question_id"]

    # 5. Wrong answer -> MISCONCEPTION (-15 -> mastery 35)
    e1 = client.post(
        f"/api/sessions/{session_id}/viva/evaluate",
        json={"question_id": question_id, "student_answer": "Because mid is faster."},
    )
    assert e1.status_code == 200
    assert e1.json()["status"] == "MISCONCEPTION"
    assert e1.json()["score_delta"] == -15
    assert e1.json()["updated_mastery_score"] == 35
    assert e1.json()["socratic_hint"] is not None
    viva_reviews = test_db.list_spaced_reviews(session_id=session_id)
    assert len(viva_reviews) == 1
    assert viva_reviews[0].stage == 1
    assert viva_reviews[0].origin == "viva"

    # 6. Dedicated hint endpoint
    h_resp = client.post(
        f"/api/sessions/{session_id}/viva/hint",
        json={"question_id": question_id, "student_answer": "Still confused"},
    )
    assert h_resp.status_code == 200
    assert "low=4" in h_resp.json()["socratic_hint"]

    # 7. Retry -> MASTERED (+25 -> mastery 60)
    e2 = client.post(
        f"/api/sessions/{session_id}/viva/evaluate",
        json={
            "question_id": question_id,
            "student_answer": "Because arr[mid] was already checked and keeping low=mid causes an infinite loop since the interval never shrinks.",
        },
    )
    assert e2.status_code == 200
    assert e2.json()["status"] == "MASTERED"
    assert e2.json()["score_delta"] == 25
    assert e2.json()["updated_mastery_score"] == 60
    assert e2.json()["socratic_hint"] is None

    # 8. Weak concept prioritization on next question
    q2_resp = client.post(f"/api/sessions/{session_id}/viva/generate", json={})
    assert q2_resp.status_code == 201
    assert q2_resp.json()["prioritized_weak_concept"] == "binary-search-bounds"

    # 9. Session detail & dashboard overview
    detail = client.get(f"/api/sessions/{session_id}")
    assert detail.status_code == 200
    assert len(detail.json()["attempts"]) == 2
    assert detail.json()["mastery"][0]["mastery_score"] == 60

    overview = client.get("/api/dashboard/overview")
    assert overview.status_code == 200
    assert overview.json()["total_sessions"] == 1
    assert overview.json()["total_attempts"] == 2

    # Editing code invalidates questions generated from the older submission
    stale = client.post(
        f"/api/sessions/{session_id}/code",
        json={"code": "def binary_search(arr, target):\n    return arr.index(target)"},
    )
    assert stale.status_code == 201
    stale_eval = client.post(
        f"/api/sessions/{session_id}/viva/evaluate",
        json={"question_id": q2_resp.json()["question_id"], "student_answer": "Use a linear search."},
    )
    assert stale_eval.status_code == 409

    # 10. Execution Replay scenarios
    scenarios = client.get("/api/replay/scenarios")
    assert scenarios.status_code == 200
    assert len(scenarios.json()) >= 2
    bs_trace = client.get("/api/replay/scenarios/binary-search-trace")
    assert bs_trace.status_code == 200
    assert bs_trace.json()["mode"] == "verified_trace"
    assert len(bs_trace.json()["steps"]) == 4
