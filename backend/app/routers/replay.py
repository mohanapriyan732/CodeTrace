
from fastapi import APIRouter, Depends, HTTPException, Request

from app.db import Database
from app.deps import get_ai_provider_manager, get_db
from app.schemas import (
    ReplayAnalyzeRequest,
    ReplayScenarioResponse,
    ReplayScenarioSummary,
)
from app.services.ai_provider_manager import AIProviderManager
from app.services.gemini_client import GeminiServiceError
from app.services.replay_service import (
    analyze_code_static_trace,
    get_scenario,
    list_scenarios,
)
from app.services.security import enforce_rate_limit, get_owner_id

router = APIRouter(prefix="/api/replay", tags=["replay"])


@router.get("/scenarios", response_model=list[ReplayScenarioSummary])
def get_replay_scenarios():
    return list_scenarios()


@router.get("/scenarios/{scenario_id}", response_model=ReplayScenarioResponse)
def get_replay_scenario(scenario_id: str):
    scenario = get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Execution replay scenario not found.")
    return scenario


@router.post(
    "/analyze",
    response_model=ReplayScenarioResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def analyze_session_code_trace(
    payload: ReplayAnalyzeRequest,
    request: Request,
    db: Database = Depends(get_db),
    ai: AIProviderManager = Depends(get_ai_provider_manager),
):
    session = db.get_session(payload.session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    latest = db.get_latest_code(payload.session_id)
    if not latest:
        raise HTTPException(status_code=400, detail="Submit code before generating a static trace.")

    _, prog_lang, code_text, _, _ = latest
    target_lang = payload.language or session.feedback_language
    try:
        return analyze_code_static_trace(
            code=code_text,
            programming_language=prog_lang,
            feedback_language=target_lang,
            gemini_client=ai,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
