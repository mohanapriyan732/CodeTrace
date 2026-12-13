from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Language(str, Enum):
    EN = "en"
    TA = "ta"


class EvaluationStatus(str, Enum):
    MASTERED = "MASTERED"
    PARTIAL = "PARTIAL"
    MISCONCEPTION = "MISCONCEPTION"


SCORE_DELTAS: dict[EvaluationStatus, int] = {
    EvaluationStatus.MASTERED: 25,
    EvaluationStatus.PARTIAL: 5,
    EvaluationStatus.MISCONCEPTION: -15,
}


class ExtractedPage(BaseModel):
    page_number: int = Field(..., ge=1)
    text: str


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int = Field(..., ge=1)
    chunk_index: int = Field(..., ge=0)
    text: str
    char_count: int = Field(..., ge=0)


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int = Field(..., ge=1)
    text: str
    score: float


class VerifiedCitation(BaseModel):
    document_id: str | None = None
    document_name: str | None = None
    chunk_id: str | None = None
    page_number: int | None = Field(default=None, ge=1)
    quote: str = ""
    verified: bool = False
    covered_in_notes: bool = False
    note: str | None = None


# ---- LLM Structured Output Schemas ----

class LLMVivaQuestionOutput(BaseModel):
    target_line: int = Field(..., ge=1)
    concept_tag: str = Field(..., min_length=1, max_length=100)
    question: str = Field(..., min_length=5)
    expected_reasoning_points: list[str] = Field(..., min_length=1, max_length=6)
    cited_chunk_id: str | None = None
    cited_page_number: int | None = Field(default=None, ge=1)
    source_quote: str = ""
    covered_in_notes: bool = True


class LLMReasoningCheck(BaseModel):
    point: str
    met: bool
    evidence: str
    evidence_label: str | None = None  # SUPPORTED BY MATERIAL / EXTERNAL KNOWLEDGE / ...


class EvidenceClaim(BaseModel):
    claim: str
    label: str  # SUPPORTED BY MATERIAL / EXTERNAL KNOWLEDGE / NOT SUPPORTED BY MATERIAL / TECHNICALLY INCORRECT / INSUFFICIENT EVIDENCE
    explanation: str
    citation: VerifiedCitation | None = None


class EvidenceAssessment(BaseModel):
    understanding_score: int = Field(..., ge=0, le=100)
    evidence_coverage: str = "INSUFFICIENT EVIDENCE"
    claims: list[EvidenceClaim] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    external_knowledge_claims: list[str] = Field(default_factory=list)
    summary: str = ""


class LLMEvaluationOutput(BaseModel):
    status: EvaluationStatus
    feedback: str = Field(..., min_length=5)
    reasoning_checks: list[LLMReasoningCheck] = Field(..., min_length=1)
    cited_chunk_id: str | None = None
    cited_page_number: int | None = Field(default=None, ge=1)
    source_quote: str = ""
    socratic_hint: str | None = None
    misconception_summary: str | None = None
    understanding_score: int | None = Field(default=None, ge=0, le=100)
    evidence_coverage: str | None = None
    claims: list[EvidenceClaim] = Field(default_factory=list)


class LLMHintOutput(BaseModel):
    socratic_hint: str = Field(..., min_length=5)
    cited_chunk_id: str | None = None
    cited_page_number: int | None = Field(default=None, ge=1)
    source_quote: str = ""


class ReplayVariable(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    value: str = Field(..., max_length=1000)


class LLMReplayStep(BaseModel):
    step_number: int = Field(..., ge=1)
    target_line: int = Field(..., ge=1)
    operation: str
    variables_before: list[ReplayVariable]
    variables_after: list[ReplayVariable]
    explanation: str
    prediction_prompt: str
    expected_prediction_key: str
    expected_prediction_value: str


class LLMReplayTraceOutput(BaseModel):
    title: str
    steps: list[LLMReplayStep] = Field(..., min_length=2, max_length=8)


# ---- API Request / Response Schemas ----

class SessionCreate(BaseModel):
    subject: str = Field("", max_length=120)
    assignment: str = Field("", max_length=240)
    programming_language: str = Field("", max_length=40)
    feedback_language: Language = Language.EN


class SessionMetadataUpdate(BaseModel):
    subject: str = Field(..., min_length=2, max_length=120)
    assignment: str = Field(..., min_length=2, max_length=240)
    programming_language: str = Field(..., min_length=1, max_length=40)
    detected_metadata_confirmed: bool = True


class SessionResponse(BaseModel):
    id: str
    subject: str
    assignment: str
    programming_language: str
    feedback_language: Language
    created_at: datetime
    document_count: int = 0
    code_submitted: bool = False
    detected_subject: str | None = None
    detected_assignment: str | None = None
    detected_programming_languages: list[str] = Field(default_factory=list)
    detected_concepts: list[str] = Field(default_factory=list)
    detection_confidence: str | None = None
    metadata_confirmed: bool = False


class DetectedMetadata(BaseModel):
    subject: str | None = None
    assignment: str | None = None
    programming_languages: list[str] = Field(default_factory=list)
    concepts: list[str] = Field(default_factory=list)
    confidence: str = "low"
    notes: list[str] = Field(default_factory=list)


class LanguageMismatch(BaseModel):
    selected_language: str
    pdf_languages: list[str] = Field(default_factory=list)
    code_language: str | None = None
    is_mismatch: bool = False
    severity: str = "none"
    message: str = ""


class DocumentUploadResponse(BaseModel):
    document_id: str
    session_id: str
    filename: str
    page_count: int
    chunk_count: int
    topic_count: int = 0
    embedding_provider: str
    pages_preview: list[ExtractedPage]
    detected_metadata: DetectedMetadata | None = None
    language_mismatch: LanguageMismatch | None = None
    session: SessionResponse | None = None


class CodeSubmitRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=50000)
    language: str | None = Field(default=None, max_length=40)
    confirm_language_mismatch: bool = False


class CodeSubmitResponse(BaseModel):
    code_id: str
    session_id: str
    language: str
    line_count: int
    numbered_preview: list[str]
    created_at: datetime
    language_mismatch: LanguageMismatch | None = None


class ReviewOutcome(BaseModel):
    action: Literal["advanced", "mastered", "reset", "unchanged"]
    review_id: str
    stage: int | None = None
    status: str = "active"
    next_review_at: datetime | None = None
    interval_days: int | None = None


class VivaGenerateRequest(BaseModel):
    focus_concept: str | None = Field(default=None, max_length=100)
    language: Language | None = None
    review_id: str | None = Field(default=None, max_length=40)


class VivaQuestionResponse(BaseModel):
    question_id: str
    session_id: str
    code_id: str
    target_line: int
    target_line_code: str
    concept_tag: str
    question: str
    expected_reasoning_points: list[str]
    citation: VerifiedCitation
    language: Language
    prioritized_weak_concept: str | None = None
    review_id: str | None = None
    created_at: datetime


class AnswerEvaluateRequest(BaseModel):
    question_id: str
    student_answer: str = Field(..., min_length=2, max_length=8000)
    language: Language | None = None


class AnswerEvaluateResponse(BaseModel):
    attempt_id: str
    question_id: str
    session_id: str
    status: EvaluationStatus
    score_delta: int
    concept_tag: str
    updated_mastery_score: int
    feedback: str
    reasoning_checks: list[LLMReasoningCheck]
    citation: VerifiedCitation
    socratic_hint: str | None = None
    misconception_summary: str | None = None
    evidence: EvidenceAssessment | None = None
    review_outcome: ReviewOutcome | None = None
    created_at: datetime


class HintRequest(BaseModel):
    question_id: str
    student_answer: str | None = Field(default=None, max_length=4000)
    language: Language | None = None


class HintResponse(BaseModel):
    question_id: str
    socratic_hint: str
    citation: VerifiedCitation
    language: Language


class ConceptMasteryItem(BaseModel):
    concept_tag: str
    mastery_score: int
    attempts_count: int
    mastered_count: int
    partial_count: int
    misconception_count: int
    last_status: EvaluationStatus | None = None
    updated_at: datetime


class AttemptHistoryItem(BaseModel):
    attempt_id: str
    question_id: str
    target_line: int
    concept_tag: str
    question: str
    student_answer: str
    status: EvaluationStatus
    score_delta: int
    feedback: str
    socratic_hint: str | None = None
    citation: VerifiedCitation
    created_at: datetime


class SessionDetailResponse(BaseModel):
    session: SessionResponse
    documents: list[dict]
    latest_code: CodeSubmitResponse | None = None
    questions: list[VivaQuestionResponse]
    attempts: list[AttemptHistoryItem]
    mastery: list[ConceptMasteryItem]


class ReplayScenarioSummary(BaseModel):
    scenario_id: str
    title: str
    language: str
    description: str
    mode: Literal["verified_trace", "static_ai_analysis"]
    step_count: int


class ReplayScenarioResponse(BaseModel):
    scenario_id: str
    title: str
    language: str
    mode: Literal["verified_trace", "static_ai_analysis"]
    disclaimer: str
    code_lines: list[str]
    steps: list[LLMReplayStep]


class DashboardOverviewResponse(BaseModel):
    total_sessions: int
    total_documents: int
    total_questions: int
    total_attempts: int
    total_study_attempts: int = 0
    repaired_misconceptions: int = 0
    status_breakdown: dict[str, int]
    study_status_breakdown: dict[str, int] = Field(default_factory=dict)
    average_mastery: float | None
    top_concepts: list[dict]


class ReplayAnalyzeRequest(BaseModel):
    session_id: str
    language: Language | None = None


# ---- Material-first Study Mode ----


class StudyQuestionType(str, Enum):
    EXPLAIN = "explain"
    WHY = "why"
    WHAT_IF = "what_if"
    COMPARE = "compare"
    SPOT_MISTAKE = "spot_mistake"
    APPLY = "apply"
    PREDICT = "predict"
    ANALYSE = "analyse"
    REPAIR = "repair"


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class LLMTopicItem(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    summary: str = Field("", max_length=600)
    concepts: list[str] = Field(default_factory=list, max_length=8)
    page_start: int = Field(..., ge=1)
    page_end: int = Field(..., ge=1)
    confidence: str = "medium"


class LLMTopicExtractionOutput(BaseModel):
    document_title: str = Field(..., min_length=1, max_length=160)
    subject: str = Field(..., min_length=2, max_length=80)
    topics: list[LLMTopicItem] = Field(..., min_length=1, max_length=12)


class LLMStudyQuestionOutput(BaseModel):
    question: str = Field(..., min_length=10, max_length=1400)
    question_type: str = Field(..., min_length=3, max_length=30)
    concept_tag: str = Field(..., min_length=1, max_length=100)
    difficulty: str = Field(..., min_length=3, max_length=20)
    expected_reasoning_points: list[str] = Field(..., min_length=1, max_length=6)
    required_points: list[str] = Field(default_factory=list, max_length=6)
    acceptable_alternatives: list[str] = Field(default_factory=list, max_length=5)
    common_misconceptions: list[str] = Field(default_factory=list, max_length=5)
    cited_chunk_id: str | None = None
    cited_page_number: int | None = Field(default=None, ge=1)
    source_quote: str = ""
    covered_in_notes: bool = False


class LLMStudyEvaluationOutput(BaseModel):
    status: EvaluationStatus
    feedback: str = Field(..., min_length=5)
    reasoning_quality: str = "developing"
    correct_points: list[str] = Field(default_factory=list, max_length=8)
    missing_points: list[str] = Field(default_factory=list, max_length=8)
    incorrect_claims: list[str] = Field(default_factory=list, max_length=8)
    reasoning_checks: list[LLMReasoningCheck] = Field(..., min_length=1)
    cited_chunk_id: str | None = None
    cited_page_number: int | None = Field(default=None, ge=1)
    source_quote: str = ""
    socratic_hint: str | None = None
    misconception_summary: str | None = None
    understanding_score: int | None = Field(default=None, ge=0, le=100)
    evidence_coverage: str | None = None
    claims: list[EvidenceClaim] = Field(default_factory=list)


class LLMAskEvidence(BaseModel):
    chunk_id: str = Field(..., min_length=1, max_length=200)
    page_number: int | None = Field(default=None, ge=1)
    quote: str = ""


class LLMAskOutput(BaseModel):
    answer: str = Field(..., min_length=1, max_length=3000)
    sufficient_evidence: bool = False
    evidence: list[LLMAskEvidence] = Field(default_factory=list, max_length=6)
    reason: str = Field("", max_length=500)


class LLMRepairOutput(BaseModel):
    question: str = Field(..., min_length=10, max_length=900)
    concept_tag: str = Field(..., min_length=1, max_length=100)
    expected_reasoning_points: list[str] = Field(..., min_length=1, max_length=6)
    cited_chunk_id: str | None = None
    cited_page_number: int | None = Field(default=None, ge=1)
    source_quote: str = ""


class TextIngestRequest(BaseModel):
    title: str = Field("Pasted study notes", min_length=1, max_length=160)
    text: str = Field(..., min_length=40, max_length=500000)


class TopicResponse(BaseModel):
    topic_id: str
    document_id: str
    document_name: str
    title: str
    subject: str | None = None
    summary: str = ""
    concepts: list[str] = Field(default_factory=list)
    page_start: int | None = None
    page_end: int | None = None
    confidence: str = "medium"
    source: str = "heuristic"
    mastery_score: int | None = None


class StudyTopicsResponse(BaseModel):
    session_id: str
    topics: list[TopicResponse]
    documents: list[dict]
    note: str | None = None
    # "missing" tells the client to recover a material whose topic map was not
    # persisted (for example, a session created before atomic initialization).
    topic_status: Literal["no_material", "ready", "missing", "failed"] = "ready"


class ReviewRecordResponse(BaseModel):
    id: str
    session_id: str
    session_subject: str = ""
    session_assignment: str = ""
    concept_tag: str
    topic_id: str | None = None
    topic_title: str
    material_id: str = ""
    material_title: str = ""
    material_available: bool = True
    stage: int = Field(..., ge=1, le=3)
    status: str = "active"
    origin: str = "study"
    next_review_at: datetime | None = None
    last_score: int | None = None
    last_status: str | None = None
    last_reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    due: bool = False
    interval_days: int = 1


class ReviewQueueResponse(BaseModel):
    due: list[ReviewRecordResponse] = Field(default_factory=list)
    upcoming: list[ReviewRecordResponse] = Field(default_factory=list)
    active_count: int = 0
    due_count: int = 0
    mastered_count: int = 0
    server_now: datetime
    demo_tools_enabled: bool = False


class StudyGenerateRequest(BaseModel):
    topic_id: str | None = None
    concept: str | None = Field(default=None, max_length=100)
    question_type: StudyQuestionType | None = None
    difficulty: Difficulty | None = None
    language: Language | None = None
    focus_weak: bool = False
    review_id: str | None = Field(default=None, max_length=40)


class StudyQuestionResponse(BaseModel):
    question_id: str
    session_id: str
    topic_id: str | None = None
    concept_tag: str
    question: str
    question_type: str
    difficulty: str
    expected_reasoning_points: list[str]
    citation: VerifiedCitation
    language: Language
    difficulty_reason: str = ""
    generation_source: str = "ai"
    parent_attempt_id: str | None = None
    review_id: str | None = None
    created_at: datetime


class StudyEvaluateRequest(BaseModel):
    question_id: str
    student_answer: str = Field(..., min_length=2, max_length=8000)
    language: Language | None = None
    repair_of_attempt_id: str | None = None


class StudyRepairRequest(BaseModel):
    attempt_id: str
    language: Language | None = None


class TopicUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=120)
    summary: str | None = Field(default=None, max_length=600)
    concepts: list[str] | None = Field(default=None, max_length=8)
    subject: str | None = Field(default=None, max_length=80)


class LanguageUpdateRequest(BaseModel):
    language: Language


class LLMCritiqueOutput(BaseModel):
    justified: bool
    corrected_status: EvaluationStatus
    reason: str = Field("", max_length=500)


class StudyEvaluateResponse(BaseModel):
    attempt_id: str
    question_id: str
    session_id: str
    status: EvaluationStatus
    score_delta: int
    concept_tag: str
    updated_mastery_score: int
    feedback: str
    reasoning_quality: str = "developing"
    correct_points: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)
    incorrect_claims: list[str] = Field(default_factory=list)
    reasoning_checks: list[LLMReasoningCheck]
    citation: VerifiedCitation
    socratic_hint: str | None = None
    misconception_summary: str | None = None
    evidence: EvidenceAssessment | None = None
    repair_question: StudyQuestionResponse | None = None
    repaired: bool = False
    review_outcome: ReviewOutcome | None = None
    created_at: datetime


class StudyAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1200)
    language: Language | None = None


class StudyAskResponse(BaseModel):
    refused: bool
    answer: str
    citations: list[VerifiedCitation] = Field(default_factory=list)
    reason: str = ""
    evidence_coverage: str = "INSUFFICIENT EVIDENCE"
    retrieved_count: int = 0


class ReviewItemResponse(BaseModel):
    concept_tag: str
    mastery_score: int
    attempts_count: int
    last_status: EvaluationStatus | None = None
    next_review_at: datetime | None = None
    review_interval_days: int = 1
    due: bool = False
    review_id: str | None = None
    topic_title: str | None = None
    material_title: str | None = None
    stage: int = 1
    status: str = "active"


class ReceiptConcept(BaseModel):
    concept_tag: str
    mastery_score: int
    attempts_count: int
    last_status: EvaluationStatus | None = None
    verified_sources: list[VerifiedCitation] = Field(default_factory=list)
    correct_points: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)


class UnderstandingReceiptResponse(BaseModel):
    session_id: str
    subject: str
    assignment: str
    generated_at: datetime
    total_study_attempts: int
    total_viva_attempts: int
    concepts: list[ReceiptConcept]
    strengths: list[str]
    weak_concepts: list[str]
    recommended_actions: list[str]
    verified_citation_count: int


class DeleteResourceResponse(BaseModel):
    deleted: bool
    id: str
