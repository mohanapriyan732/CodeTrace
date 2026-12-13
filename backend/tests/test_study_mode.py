import re
from datetime import UTC, datetime

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.db import Database
from app.deps import (
    get_db,
    get_rag_service,
    get_storage_service,
    get_study_evaluator,
    get_study_generator,
    get_topic_service,
)
from app.main import create_app
from app.schemas import (
    EvaluationStatus,
    EvidenceClaim,
    Language,
    LLMAskEvidence,
    LLMAskOutput,
    LLMCritiqueOutput,
    LLMEvaluationOutput,
    LLMReasoningCheck,
    LLMRepairOutput,
    LLMStudyEvaluationOutput,
    LLMStudyQuestionOutput,
    LLMTopicExtractionOutput,
    LLMTopicItem,
    RetrievedChunk,
    VerifiedCitation,
)
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService
from app.services.review_service import SpacedRepetitionService
from app.services.storage_service import StorageError
from app.services.study_evaluator import StudyEvaluatorService
from app.services.study_generator import StudyGeneratorService, StudyGroundingError
from app.services.topic_service import TopicExtractionService


def _pdf_bytes(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_textbox((72, 72, 540, 740), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


BIOLOGY_PAGES = [
    "Photosynthesis converts light energy into chemical energy. Chlorophyll absorbs red and blue light in the chloroplast. "
    "The light-dependent reactions split water and release oxygen, producing ATP and NADPH.",
    "The Calvin cycle fixes carbon dioxide into glucose using RuBisCO in the stroma. The overall equation is "
    "6CO2 + 6H2O + light -> C6H12O6 + 6O2. The rate is limited by light intensity, CO2 concentration and temperature.",
    "Cellular respiration releases energy from glucose. Glycolysis yields pyruvate and ATP in the cytoplasm. "
    "The Krebs cycle produces NADH and FADH2, and oxidative phosphorylation uses oxygen as the final electron acceptor.",
]


class ScriptedAI:
    """Routes each response schema to a queued scripted output."""

    def __init__(self, *, topic=None, question=None, evaluation=None, critique=None, ask=None, repair=None):
        self.topic = topic
        self.question = question
        self.evaluation = evaluation
        self.critique = critique
        self.ask = ask
        self.repair = repair
        self.calls: list[type] = []

    def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
        self.calls.append(response_schema)
        if response_schema is LLMTopicExtractionOutput:
            return self.topic
        if response_schema is LLMStudyQuestionOutput:
            return self.question
        if response_schema is LLMStudyEvaluationOutput:
            return self.evaluation
        if response_schema is LLMCritiqueOutput:
            return self.critique
        if response_schema is LLMAskOutput:
            return self.ask
        if response_schema is LLMRepairOutput:
            return self.repair
        raise AssertionError(f"Unexpected schema {response_schema}")


def _app(db: Database, *, rag=None, topics_ai=None, generator_ai=None, evaluator_ai=None, storage=None):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    if storage is not None:
        app.dependency_overrides[get_storage_service] = lambda: storage
    app.dependency_overrides[get_rag_service] = lambda: rag or RAGService(GeminiClient(api_key=""))
    app.dependency_overrides[get_topic_service] = lambda: TopicExtractionService(
        gemini_client=topics_ai or GeminiClient(api_key="")
    )
    app.dependency_overrides[get_study_generator] = lambda: StudyGeneratorService(
        gemini_client=generator_ai or GeminiClient(api_key="")
    )
    app.dependency_overrides[get_study_evaluator] = lambda: StudyEvaluatorService(
        gemini_client=evaluator_ai or GeminiClient(api_key="")
    )
    return app


def _new_session(client: TestClient, subject: str = "Biology") -> str:
    response = client.post(
        "/api/sessions",
        json={
            "subject": subject,
            "assignment": "Photosynthesis",
            "programming_language": "unspecified",
            "feedback_language": "en",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload(client: TestClient, session_id: str, pages=None, name="biology_notes.pdf"):
    response = client.post(
        f"/api/sessions/{session_id}/documents",
        files={"file": (name, _pdf_bytes(pages or BIOLOGY_PAGES), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_topic_extraction_heuristic_is_subject_independent():
    service = TopicExtractionService(gemini_client=GeminiClient(api_key=""))
    from app.schemas import ExtractedPage

    pages = [
        ExtractedPage(page_number=i + 1, text=t)
        for i, t in enumerate(BIOLOGY_PAGES)
    ]
    result = service.extract_topics("biology_notes.pdf", pages)
    assert result["source"] == "heuristic"
    assert result["topics"], "heuristic must always return at least one topic"
    assert result["subject"].lower() != "web development"
    for topic in result["topics"]:
        assert 1 <= topic["page_start"] <= topic["page_end"] <= 3


def test_topic_extraction_clamps_fabricated_pages():
    ai = ScriptedAI(
        topic=LLMTopicExtractionOutput(
            document_title="Biology notes",
            subject="Biology",
            topics=[
                LLMTopicItem(
                    title="Photosynthesis",
                    summary="Light reactions and Calvin cycle.",
                    concepts=["Chlorophyll", "RuBisCO"],
                    page_start=1,
                    page_end=99,
                    confidence="high",
                )
            ],
        )
    )
    service = TopicExtractionService(gemini_client=ai)
    from app.schemas import ExtractedPage

    pages = [ExtractedPage(page_number=i + 1, text=t) for i, t in enumerate(BIOLOGY_PAGES)]
    result = service.extract_topics("biology_notes.pdf", pages)
    assert result["source"] == "ai"
    assert result["subject"] == "Biology"
    assert result["topics"][0]["page_end"] == 3


def test_ai_topic_map_fills_uncovered_pages():
    ai = ScriptedAI(
        topic=LLMTopicExtractionOutput(
            document_title="Biology notes",
            subject="Biology",
            topics=[
                LLMTopicItem(
                    title="Photosynthesis",
                    summary="Only page one was mapped by the model.",
                    concepts=["Chlorophyll"],
                    page_start=1,
                    page_end=1,
                )
            ],
        )
    )
    from app.schemas import ExtractedPage

    pages = [ExtractedPage(page_number=i + 1, text=t) for i, t in enumerate(BIOLOGY_PAGES)]
    result = TopicExtractionService(gemini_client=ai).extract_topics("biology_notes.pdf", pages)

    covered: set[int] = set()
    for topic in result["topics"]:
        covered.update(range(topic["page_start"], topic["page_end"] + 1))
    assert {1, 2, 3} <= covered
    assert len(result["topics"]) >= 2
    assert any(t["page_start"] <= 2 and t["confidence"] == "low" for t in result["topics"])


def test_material_only_study_flow_requires_no_code(tmp_path):
    db = Database(db_path=str(tmp_path / "study.db"))
    topic_ai = ScriptedAI(
        topic=LLMTopicExtractionOutput(
            document_title="Biology notes",
            subject="Biology",
            topics=[
                LLMTopicItem(
                    title="Photosynthesis",
                    summary="Light reactions and the Calvin cycle.",
                    concepts=["Chlorophyll", "RuBisCO"],
                    page_start=1,
                    page_end=2,
                    confidence="high",
                )
            ],
        )
    )

    class GroundedQuestionAI:
        def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
            assert response_schema is LLMStudyQuestionOutput
            match = re.search(r"\[chunk_id=([^\s|]+) \| page=(\d+)[^\]]*\]\n(.+)", user_prompt)
            assert match
            chunk_id, page, text = match.group(1), int(match.group(2)), match.group(3)
            quote = text.strip()[:90]
            return LLMStudyQuestionOutput(
                question="Why does the Calvin cycle stop when ATP and NADPH run out?",
                question_type="why",
                concept_tag="calvin-cycle-energy-coupling",
                difficulty="intermediate",
                expected_reasoning_points=[
                    "ATP and NADPH are consumed to fix carbon dioxide",
                    "Without them the reduction step cannot proceed",
                ],
                required_points=["ATP and NADPH are consumed"],
                cited_chunk_id=chunk_id,
                cited_page_number=page,
                source_quote=quote,
                covered_in_notes=True,
            )

    client = TestClient(_app(db, topics_ai=topic_ai, generator_ai=GroundedQuestionAI()))
    sid = _new_session(client)
    _upload(client, sid)

    topics = client.get(f"/api/sessions/{sid}/study/topics").json()
    assert topics["topics"][0]["title"] == "Photosynthesis"
    assert topics["topics"][0]["subject"] == "Biology"

    refreshed = client.post(f"/api/sessions/{sid}/study/topics/refresh")
    assert refreshed.status_code == 200, refreshed.text
    topic_id = refreshed.json()["topics"][0]["topic_id"]
    edited = client.patch(
        f"/api/sessions/{sid}/study/topics/{topic_id}",
        json={"title": "Photosynthesis (edited)", "concepts": ["Chlorophyll", "RuBisCO"]},
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["title"] == "Photosynthesis (edited)"
    assert edited.json()["concepts"] == ["Chlorophyll", "RuBisCO"]

    generated = client.post(f"/api/sessions/{sid}/study/generate", json={})
    assert generated.status_code == 201, generated.text
    body = generated.json()
    assert body["citation"]["verified"] is True
    assert body["citation"]["page_number"] in (1, 2)
    assert body["question"].startswith("Why does the Calvin cycle")

    detail = client.get(f"/api/sessions/{sid}").json()
    assert detail["session"]["code_submitted"] is False
    assert detail["latest_code"] is None

    language = client.patch(f"/api/sessions/{sid}/language", json={"language": "ta"})
    assert language.status_code == 200, language.text
    assert language.json()["feedback_language"] == "ta"
    assert client.get(f"/api/sessions/{sid}").json()["session"]["feedback_language"] == "ta"


def test_ungrounded_question_is_rejected(tmp_path):
    db = Database(db_path=str(tmp_path / "ground.db"))
    chunk = RetrievedChunk(
        chunk_id="doc_p1_c0",
        document_id="doc",
        document_name="notes.pdf",
        page_number=1,
        text="Photosynthesis converts light energy into chemical energy in chloroplasts.",
        score=0.7,
    )
    bad = LLMStudyQuestionOutput(
        question="What is photosynthesis?",
        question_type="explain",
        concept_tag="photosynthesis",
        difficulty="beginner",
        expected_reasoning_points=["light energy is converted"],
        cited_chunk_id="doc_p1_c0",
        cited_page_number=1,
        source_quote="This quote does not exist anywhere in the chunk.",
        covered_in_notes=True,
    )
    service = StudyGeneratorService(gemini_client=ScriptedAI(question=bad))
    with pytest.raises(StudyGroundingError):
        service.generate_question(
            subject="Biology",
            assignment="Photosynthesis",
            topic_title="Photosynthesis",
            topic_summary="",
            concepts=["photosynthesis"],
            retrieved_chunks=[chunk],
            weak_concepts=[],
            language=Language.EN,
        )


def _evaluation(**overrides) -> LLMStudyEvaluationOutput:
    base = dict(
        status=EvaluationStatus.MASTERED,
        feedback="You explained the mechanism.",
        reasoning_quality="strong",
        correct_points=["ATP is consumed"],
        missing_points=[],
        incorrect_claims=[],
        reasoning_checks=[LLMReasoningCheck(point="ATP consumed", met=True, evidence="Stated.")],
        cited_chunk_id="doc_p1_c0",
        cited_page_number=1,
        source_quote="Photosynthesis converts light energy",
        claims=[],
    )
    base.update(overrides)
    return LLMStudyEvaluationOutput(**base)


def _chunk() -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="doc_p1_c0",
        document_id="doc",
        document_name="notes.pdf",
        page_number=1,
        text="Photosynthesis converts light energy into chemical energy in chloroplasts using chlorophyll.",
        score=0.8,
    )


def test_claim_level_citation_is_server_verified():
    fake = ScriptedAI(
        critique=LLMCritiqueOutput(justified=True, corrected_status=EvaluationStatus.MASTERED, reason="Complete."),
        evaluation=_evaluation(
            claims=[
                EvidenceClaim(
                    claim="Chlorophyll absorbs light",
                    label="SUPPORTED BY MATERIAL",
                    explanation="Claimed support.",
                    citation=VerifiedCitation(
                        document_id="doc",
                        document_name="notes.pdf",
                        chunk_id="doc_p1_c0",
                        page_number=1,
                        quote="A quote the model invented",
                        verified=True,
                    ),
                )
            ]
        )
    )
    service = StudyEvaluatorService(gemini_client=fake)
    result, _, _, evidence, _ = service.evaluate_answer(
        question="Why is chlorophyll important?",
        topic_title="Photosynthesis",
        concept_tag="chlorophyll",
        expected_reasoning_points=["absorbs light"],
        rubric={"required_points": ["absorbs light"]},
        student_answer="Chlorophyll absorbs light energy in the chloroplast and converts it to chemical energy.",
        retrieved_chunks=[_chunk()],
    )
    assert result.status == EvaluationStatus.MASTERED
    claim = evidence.claims[0]
    assert claim.label == "INSUFFICIENT EVIDENCE"
    assert claim.citation is None


def test_keyword_stuffing_and_off_topic_guards():
    # MASTERED with no reasoning check met -> downgraded to PARTIAL.
    stuffing = ScriptedAI(
        evaluation=_evaluation(
            status=EvaluationStatus.MASTERED,
            reasoning_checks=[LLMReasoningCheck(point="mechanism", met=False, evidence="Not explained.")],
            correct_points=[],
        )
    )
    service = StudyEvaluatorService(gemini_client=stuffing)
    result, delta, _, _, _ = service.evaluate_answer(
        question="Why does chlorophyll absorb light?",
        topic_title="Photosynthesis",
        concept_tag="chlorophyll",
        expected_reasoning_points=["absorbs light"],
        rubric={"required_points": ["absorbs light"]},
        student_answer="Chlorophyll. Light. Energy. Chloroplast. Photosynthesis. Pigment. Absorption.",
        retrieved_chunks=[_chunk()],
    )
    assert result.status == EvaluationStatus.PARTIAL
    assert delta == 5

    # Off-topic answer gets no positive credit.
    off_topic = ScriptedAI(evaluation=_evaluation(status=EvaluationStatus.PARTIAL))
    service = StudyEvaluatorService(gemini_client=off_topic)
    result, delta, _, _, _ = service.evaluate_answer(
        question="Why does chlorophyll absorb light?",
        topic_title="Photosynthesis",
        concept_tag="chlorophyll",
        expected_reasoning_points=["absorbs light"],
        rubric={"required_points": ["absorbs light"]},
        student_answer="The French Revolution changed taxation and the monarchy in 1789.",
        retrieved_chunks=[_chunk()],
    )
    assert result.status == EvaluationStatus.MISCONCEPTION
    assert delta == -15


def test_selective_second_pass_downgrades_thin_mastered():
    fake = ScriptedAI(
        evaluation=_evaluation(
            status=EvaluationStatus.MASTERED,
            reasoning_checks=[LLMReasoningCheck(point="ATP", met=True, evidence="Mentioned.")],
        ),
        critique=LLMCritiqueOutput(
            justified=False,
            corrected_status=EvaluationStatus.PARTIAL,
            reason="The causal link between light reactions and the Calvin cycle is missing.",
        ),
    )
    service = StudyEvaluatorService(gemini_client=fake)
    result, delta, _, _, _ = service.evaluate_answer(
        question="Why does the Calvin cycle need ATP?",
        topic_title="Photosynthesis",
        concept_tag="calvin-cycle",
        expected_reasoning_points=["ATP drives carbon fixation", "NADPH reduces the intermediate"],
        rubric={"required_points": ["ATP drives carbon fixation", "NADPH reduces the intermediate"]},
        student_answer="It needs ATP because the Calvin cycle uses energy to fix carbon dioxide.",
        retrieved_chunks=[_chunk()],
    )
    assert result.status == EvaluationStatus.PARTIAL
    assert delta == 5
    assert LLMCritiqueOutput in fake.calls


def test_ask_material_refuses_without_verified_quote(tmp_path):
    db = Database(db_path=str(tmp_path / "ask.db"))

    class AskAI:
        def __init__(self, output):
            self.output = output

        def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
            assert response_schema is LLMAskOutput
            return self.output

    in_scope = AskAI(
        LLMAskOutput(
            answer="Chlorophyll absorbs light in the chloroplast (p. 1).",
            sufficient_evidence=True,
            evidence=[LLMAskEvidence(chunk_id="PLACEHOLDER", page_number=1, quote="Photosynthesis converts light energy")],
        )
    )
    client = TestClient(_app(db, topics_ai=ScriptedAI(topic=LLMTopicExtractionOutput(
        document_title="Biology", subject="Biology",
        topics=[LLMTopicItem(title="Photosynthesis", concepts=["Chlorophyll"], page_start=1, page_end=3)],
    ))))
    sid = _new_session(client)
    _upload(client, sid)

    # Point the fake evidence at the real chunk id.
    chunks, _, _ = db.get_session_chunks(sid)
    in_scope.output.evidence[0].chunk_id = chunks[0].chunk_id
    app = _app(db, topics_ai=ScriptedAI(), generator_ai=in_scope)
    client2 = TestClient(app, cookies=client.cookies)
    ok = client2.post(f"/api/sessions/{sid}/study/ask", json={"question": "What does chlorophyll do?"})
    assert ok.status_code == 200, ok.text
    assert ok.json()["refused"] is False
    assert ok.json()["citations"][0]["verified"] is True

    # Model claims sufficiency but the quote is fabricated -> honest refusal.
    in_scope.output.sufficient_evidence = True
    in_scope.output.evidence[0].quote = "A quote that is not in the document"
    app = _app(db, topics_ai=ScriptedAI(), generator_ai=in_scope)
    client3 = TestClient(app, cookies=client.cookies)
    refused = client3.post(f"/api/sessions/{sid}/study/ask", json={"question": "Explain the causes of the French Revolution."})
    assert refused.status_code == 200
    body = refused.json()
    assert body["refused"] is True
    assert body["citations"] == []
    assert "not covered" in body["answer"].lower()


def test_text_ingestion_deletion_and_ownership(tmp_path):
    db = Database(db_path=str(tmp_path / "docs.db"))
    client = TestClient(_app(db))
    sid = _new_session(client, subject="History")

    short = client.post(f"/api/sessions/{sid}/documents/text", json={"title": "Short", "text": "too short"})
    assert short.status_code in (400, 422)

    text = (
        "The Industrial Revolution began in Britain in the eighteenth century. "
        "Mechanised textile production and steam power raised output. "
        "Urbanisation increased rapidly, while working conditions and child labour became major social issues."
    )
    ingested = client.post(f"/api/sessions/{sid}/documents/text", json={"title": "Industrial Revolution", "text": text})
    assert ingested.status_code == 201, ingested.text
    doc_id = ingested.json()["document_id"]
    assert ingested.json()["chunk_count"] >= 1

    topics = client.get(f"/api/sessions/{sid}/study/topics").json()
    assert topics["topics"], "text ingestion must create visible topics"

    # A study question that cites this document but is not tied to one topic must
    # also be removed when the document is deleted.
    chunks, _, _ = db.get_session_chunks(sid)
    citation = VerifiedCitation(
        document_id=chunks[0].document_id,
        document_name=chunks[0].document_name,
        chunk_id=chunks[0].chunk_id,
        page_number=chunks[0].page_number,
        quote=chunks[0].text[:60],
        verified=True,
        covered_in_notes=True,
    )
    orphan_question = db.save_study_question(
        session_id=sid,
        topic_id=None,
        concept_tag="steam-power",
        question="Why did steam power matter?",
        question_type="why",
        difficulty="intermediate",
        expected_reasoning_points=["mechanised production"],
        rubric={},
        citation=citation,
        language=Language.EN,
    )
    db.record_study_attempt(
        question_id=orphan_question.question_id,
        session_id=sid,
        concept_tag="steam-power",
        student_answer="It powered machines.",
        status=EvaluationStatus.PARTIAL,
        score_delta=5,
        feedback="Partly.",
        reasoning_checks=[LLMReasoningCheck(point="power", met=True, evidence="stated")],
        citation=citation,
        socratic_hint=None,
        misconception_summary=None,
        reasoning_quality="developing",
        correct_points=[],
        missing_points=[],
        incorrect_claims=[],
        evidence=None,
    )

    # Another owner cannot see or delete this document.
    other = TestClient(_app(db))
    assert other.delete(f"/api/sessions/{sid}/documents/{doc_id}").status_code == 404

    deleted = client.delete(f"/api/sessions/{sid}/documents/{doc_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    chunks, _, _ = db.get_session_chunks(sid)
    assert chunks == []
    assert db.get_study_question(orphan_question.question_id) is None
    assert db.list_study_attempts(sid) == []

    # Session deletion cascades and is owner-scoped.
    sid2 = _new_session(client)
    _upload(client, sid2)
    assert other.delete(f"/api/sessions/{sid2}").status_code == 404
    assert client.delete(f"/api/sessions/{sid2}").status_code == 200
    assert client.get(f"/api/sessions/{sid2}").status_code == 404


def test_paste_text_works_when_storage_is_unavailable_but_pdf_fails_clearly(tmp_path):
    class FailingStorage:
        backend = "supabase"
        bucket = "noevanta-materials"

        def put(self, *args, **kwargs):
            raise StorageError("Supabase Storage could not be reached.", code="unavailable")

        def delete(self, *args, **kwargs):
            raise StorageError("Supabase Storage could not be reached.", code="unavailable")

        def health(self):
            return False

    db = Database(db_path=str(tmp_path / "storage_failure.db"))
    client = TestClient(_app(db, storage=FailingStorage()))
    sid = _new_session(client)

    text = (
        "Photosynthesis converts light energy into chemical energy. "
        "Chlorophyll absorbs light in the chloroplast, and the Calvin cycle uses ATP and NADPH."
    )
    pasted = client.post(
        f"/api/sessions/{sid}/documents/text",
        json={"title": "Pasted notes", "text": text},
    )
    assert pasted.status_code == 201, pasted.text

    pdf = client.post(
        f"/api/sessions/{sid}/documents",
        files={"file": ("biology.pdf", _pdf_bytes(BIOLOGY_PAGES), "application/pdf")},
    )
    assert pdf.status_code == 503
    assert "Storage is temporarily unavailable" in pdf.json()["detail"]

    documents = client.get(f"/api/sessions/{sid}/documents").json()["documents"]
    assert len(documents) == 1
    assert documents[0]["source_type"] == "text"


def test_spaced_repetition_schedule_is_stored(tmp_path):
    db = Database(db_path=str(tmp_path / "srs.db"))
    sid = db.create_session("Biology", "Photosynthesis", "unspecified", Language.EN, owner_id="owner").id
    service = SpacedRepetitionService(db)
    now = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)

    review = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="chlorophyll",
        topic_id=None,
        topic_title="Chlorophyll",
        material_id="doc-1",
        material_title="biology.pdf",
        origin="study",
        last_score=35,
        last_status="MISCONCEPTION",
        now=now,
    )
    assert review["stage"] == 1
    assert datetime.fromisoformat(review["next_review_at"]) == now.replace(day=2)

    first = service.complete_review(
        review["id"],
        passed=True,
        score=75,
        last_status="MASTERED",
        question_id="q1",
        now=now,
    )
    assert first.action == "advanced"
    assert first.stage == 2
    assert first.interval_days == 3
    assert first.next_review_at == now.replace(day=4)

    # The same question cannot advance a review twice.
    duplicate = service.complete_review(
        review["id"],
        passed=True,
        score=100,
        last_status="MASTERED",
        question_id="q1",
        now=now,
    )
    assert duplicate.action == "unchanged"
    assert duplicate.stage == 2

    second = service.complete_review(
        review["id"],
        passed=True,
        score=80,
        last_status="MASTERED",
        question_id="q2",
        now=now,
    )
    assert second.stage == 3
    assert second.interval_days == 7

    mastered = service.complete_review(
        review["id"],
        passed=True,
        score=90,
        last_status="MASTERED",
        question_id="q3",
        now=now,
    )
    assert mastered.action == "mastered"
    assert mastered.status == "mastered"
    assert mastered.next_review_at is None

    # A new weak result resets the identity to Stage 1 / +1 day.
    reset = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="chlorophyll",
        topic_id=None,
        topic_title="Chlorophyll",
        material_id="doc-1",
        material_title="biology.pdf",
        origin="study",
        last_score=25,
        last_status="MISCONCEPTION",
        now=now,
    )
    assert reset["stage"] == 1
    assert reset["status"] == "active"
    assert datetime.fromisoformat(reset["next_review_at"]) == now.replace(day=2)


def test_repair_loop_records_repaired(tmp_path):
    db = Database(db_path=str(tmp_path / "repair.db"))

    class RepairAI:
        def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
            if response_schema is LLMRepairOutput:
                match = re.search(r"\[chunk_id=([^\s|]+) \| page=(\d+)[^\]]*\]\n(.+)", user_prompt)
                chunk_id, page, text = match.group(1), int(match.group(2)), match.group(3)
                return LLMRepairOutput(
                    question="Which molecule actually donates the electrons that reduce the intermediate?",
                    concept_tag="calvin-cycle",
                    expected_reasoning_points=["NADPH donates electrons"],
                    cited_chunk_id=chunk_id,
                    cited_page_number=page,
                    source_quote=text.strip()[:80],
                )
            if response_schema is LLMStudyEvaluationOutput:
                return _evaluation(
                    status=EvaluationStatus.MASTERED,
                    feedback="Now the electron source is correct.",
                    reasoning_checks=[LLMReasoningCheck(point="NADPH", met=True, evidence="Stated.")],
                    cited_chunk_id=None,
                    cited_page_number=None,
                    source_quote="",
                )
            if response_schema is LLMCritiqueOutput:
                return LLMCritiqueOutput(
                    justified=True, corrected_status=EvaluationStatus.MASTERED, reason="The causal link is correct."
                )
            raise AssertionError(response_schema)

    client = TestClient(_app(db, generator_ai=RepairAI(), evaluator_ai=RepairAI()))
    sid = _new_session(client)
    _upload(client, sid)
    chunks, _, _ = db.get_session_chunks(sid)
    original = db.save_study_question(
        session_id=sid,
        topic_id=None,
        concept_tag="calvin-cycle",
        question="What drives carbon fixation?",
        question_type="why",
        difficulty="intermediate",
        expected_reasoning_points=["ATP and NADPH"],
        rubric={"required_points": ["ATP and NADPH"]},
        citation=VerifiedCitation(
            document_id=chunks[0].document_id,
            document_name=chunks[0].document_name,
            chunk_id=chunks[0].chunk_id,
            page_number=chunks[0].page_number,
            quote=chunks[0].text[:60],
            verified=True,
            covered_in_notes=True,
        ),
        language=Language.EN,
    )
    attempt_id, _, _, _ = db.record_study_attempt(
        question_id=original.question_id,
        session_id=sid,
        concept_tag="calvin-cycle",
        student_answer="It is powered by water.",
        status=EvaluationStatus.MISCONCEPTION,
        score_delta=-15,
        feedback="Water is split in the light reactions, not the Calvin cycle.",
        reasoning_checks=[LLMReasoningCheck(point="energy source", met=False, evidence="Wrong source.")],
        citation=VerifiedCitation(),
        socratic_hint="What molecules are produced by the light reactions?",
        misconception_summary="Confused water with ATP/NADPH.",
        reasoning_quality="weak",
        correct_points=[],
        missing_points=["ATP and NADPH provide energy and reducing power"],
        incorrect_claims=["water powers the Calvin cycle"],
        evidence=None,
    )

    repair = client.post(f"/api/sessions/{sid}/study/repair", json={"attempt_id": attempt_id})
    assert repair.status_code == 201, repair.text
    repair_q = repair.json()
    assert repair_q["parent_attempt_id"] == attempt_id
    assert repair_q["citation"]["verified"] is True

    evaluated = client.post(
        f"/api/sessions/{sid}/study/evaluate",
        json={
            "question_id": repair_q["question_id"],
            "student_answer": "NADPH donates electrons and ATP provides energy to fix carbon dioxide in the Calvin cycle.",
            "repair_of_attempt_id": attempt_id,
        },
    )
    assert evaluated.status_code == 200, evaluated.text
    assert evaluated.json()["repaired"] is True
    stored = db.get_study_attempt(attempt_id, sid)
    assert stored["repaired"] == 1


def test_receipt_uses_recorded_attempts(tmp_path):
    db = Database(db_path=str(tmp_path / "receipt.db"))
    client = TestClient(_app(db))
    sid = _new_session(client)
    chunks = []
    _upload(client, sid)
    chunks, _, _ = db.get_session_chunks(sid)
    question = db.save_study_question(
        session_id=sid,
        topic_id=None,
        concept_tag="photosynthesis",
        question="Why do plants need light?",
        question_type="why",
        difficulty="beginner",
        expected_reasoning_points=["light drives the light reactions"],
        rubric={},
        citation=VerifiedCitation(
            document_id=chunks[0].document_id,
            document_name=chunks[0].document_name,
            chunk_id=chunks[0].chunk_id,
            page_number=chunks[0].page_number,
            quote=chunks[0].text[:60],
            verified=True,
            covered_in_notes=True,
        ),
        language=Language.EN,
    )
    db.record_study_attempt(
        question_id=question.question_id,
        session_id=sid,
        concept_tag="photosynthesis",
        student_answer="Light powers the light reactions.",
        status=EvaluationStatus.MASTERED,
        score_delta=25,
        feedback="Good.",
        reasoning_checks=[LLMReasoningCheck(point="light", met=True, evidence="stated")],
        citation=VerifiedCitation(
            document_id=chunks[0].document_id,
            document_name=chunks[0].document_name,
            chunk_id=chunks[0].chunk_id,
            page_number=chunks[0].page_number,
            quote=chunks[0].text[:60],
            verified=True,
            covered_in_notes=True,
        ),
        socratic_hint=None,
        misconception_summary=None,
        reasoning_quality="strong",
        correct_points=["light drives reactions"],
        missing_points=[],
        incorrect_claims=[],
        evidence=None,
    )

    receipt = client.get(f"/api/sessions/{sid}/study/receipt").json()
    assert receipt["total_study_attempts"] == 1
    assert receipt["verified_citation_count"] == 1
    assert receipt["concepts"][0]["concept_tag"] == "photosynthesis"
    assert receipt["recommended_actions"]

def test_review_question_advances_schedule_end_to_end(tmp_path):
    db = Database(db_path=str(tmp_path / "review_flow.db"))
    service = SpacedRepetitionService(db)

    class GroundedReviewAI:
        def generate_structured(self, system_prompt, user_prompt, response_schema, temperature=0.2):
            if response_schema is LLMStudyQuestionOutput:
                match = re.search(r"\[chunk_id=([^\s|]+) \| page=(\d+)[^\]]*\]\n(.+)", user_prompt)
                assert match
                chunk_id, page, text = match.group(1), int(match.group(2)), match.group(3)
                return LLMStudyQuestionOutput(
                    question="Why is ATP required to fix carbon dioxide in the Calvin cycle?",
                    question_type="why",
                    concept_tag="calvin-cycle",
                    difficulty="intermediate",
                    expected_reasoning_points=["ATP provides energy for carbon fixation"],
                    required_points=["ATP provides energy"],
                    cited_chunk_id=chunk_id,
                    cited_page_number=page,
                    source_quote=text.strip()[:90],
                    covered_in_notes=True,
                )
            if response_schema is LLMStudyEvaluationOutput:
                return _evaluation(
                    status=EvaluationStatus.MASTERED,
                    feedback="You explained the energy coupling correctly.",
                    reasoning_checks=[LLMReasoningCheck(point="ATP", met=True, evidence="Stated.")],
                    cited_chunk_id=None,
                    cited_page_number=None,
                    source_quote="",
                )
            if response_schema is LLMCritiqueOutput:
                return LLMCritiqueOutput(
                    justified=True, corrected_status=EvaluationStatus.MASTERED, reason="Complete."
                )
            raise AssertionError(response_schema)

    client = TestClient(_app(db, generator_ai=GroundedReviewAI(), evaluator_ai=GroundedReviewAI()))
    sid = _new_session(client)
    _upload(client, sid)
    review = service.enroll_weak_concept(
        session_id=sid,
        concept_tag="calvin-cycle",
        topic_id=None,
        topic_title="Calvin cycle",
        material_id="",
        material_title="biology.pdf",
        origin="study",
        last_score=40,
        last_status="MISCONCEPTION",
    )

    generated = client.post(f"/api/sessions/{sid}/study/generate", json={"review_id": review["id"]})
    assert generated.status_code == 201, generated.text
    body = generated.json()
    assert body["review_id"] == review["id"]

    answer = (
        "ATP provides the energy and NADPH the reducing power for the Calvin cycle, "
        "so RuBisCO can fix carbon dioxide into an organic intermediate that is "
        "subsequently reduced into glucose in the stroma."
    )
    evaluated = client.post(
        f"/api/sessions/{sid}/study/evaluate",
        json={"question_id": body["question_id"], "student_answer": answer},
    )
    assert evaluated.status_code == 200, evaluated.text
    outcome = evaluated.json()["review_outcome"]
    assert outcome["action"] == "advanced"
    assert outcome["stage"] == 2
    assert outcome["interval_days"] == 3
    assert db.get_spaced_review(review["id"])["stage"] == 2

    # Re-evaluating the same question cannot advance the review twice.
    duplicate = client.post(
        f"/api/sessions/{sid}/study/evaluate",
        json={"question_id": body["question_id"], "student_answer": answer},
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["review_outcome"]["action"] == "unchanged"
    assert db.get_spaced_review(review["id"])["stage"] == 2
