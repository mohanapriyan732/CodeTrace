from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.config import get_settings
from app.db import Database
from app.deps import get_db
from app.schemas import (
    CodeSubmitResponse,
    DashboardOverviewResponse,
    DeleteResourceResponse,
    LanguageUpdateRequest,
    SessionCreate,
    SessionDetailResponse,
    SessionMetadataUpdate,
    SessionResponse,
)
from app.services.security import get_owner_id

router = APIRouter(prefix="/api", tags=["sessions"])


@router.post("/sessions", response_model=SessionResponse, status_code=201)
def create_session(payload: SessionCreate, request: Request, response: Response, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request, response)
    return db.create_session(
        subject=payload.subject,
        assignment=payload.assignment,
        programming_language=payload.programming_language,
        feedback_language=payload.feedback_language,
        owner_id=owner_id,
    )


@router.get("/sessions", response_model=list[SessionResponse])
def list_sessions(request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    return db.list_sessions(owner_id=owner_id)


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
def get_session_detail(session_id: str, request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    docs = db.list_documents(session_id)
    latest = db.get_latest_code(session_id)
    latest_code = None
    if latest:
        code_id, lang, code_text, line_count, created_at = latest
        latest_code = CodeSubmitResponse(
            code_id=code_id,
            session_id=session_id,
            language=lang,
            line_count=line_count,
            numbered_preview=[f"{i + 1}: {ln}" for i, ln in enumerate(code_text.splitlines())],
            created_at=created_at,
        )

    return SessionDetailResponse(
        session=session,
        documents=docs,
        latest_code=latest_code,
        questions=db.list_questions(session_id),
        attempts=db.list_attempts(session_id),
        mastery=db.get_mastery(session_id),
    )


@router.patch("/sessions/{session_id}/metadata", response_model=SessionResponse)
def update_session_metadata(
    session_id: str,
    payload: SessionMetadataUpdate,
    request: Request,
    db: Database = Depends(get_db),
):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    updated = db.update_session_metadata(
        session_id,
        subject=payload.subject,
        assignment=payload.assignment,
        programming_language=payload.programming_language,
        detected_metadata_confirmed=payload.detected_metadata_confirmed,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Session not found.")
    # ensure owner scoping on readback
    return db.get_session(session_id, owner_id=owner_id) or updated


@router.get("/sessions/{session_id}/code")
def get_latest_code(session_id: str, request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    latest = db.get_latest_code(session_id)
    if not latest:
        return {"submitted": False, "code": ""}
    code_id, lang, code_text, line_count, created_at = latest
    return {
        "submitted": True,
        "code_id": code_id,
        "language": lang,
        "code": code_text,
        "line_count": line_count,
        "created_at": created_at,
    }


@router.get("/sessions/{session_id}/mastery")
def get_session_mastery(session_id: str, request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {
        "session_id": session_id,
        "mastery": db.get_mastery(session_id),
        "weak_concepts": db.get_weak_concepts(session_id),
        "attempts": db.list_attempts(session_id),
    }


@router.patch("/sessions/{session_id}/language", response_model=SessionResponse)
def update_session_language(
    session_id: str,
    payload: LanguageUpdateRequest,
    request: Request,
    db: Database = Depends(get_db),
):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    updated = db.update_session_language(session_id, payload.language)
    if not updated:
        raise HTTPException(status_code=404, detail="Session not found.")
    return db.get_session(session_id, owner_id=owner_id) or updated


@router.delete("/sessions/{session_id}", response_model=DeleteResourceResponse)
def delete_session(
    session_id: str,
    request: Request,
    db: Database = Depends(get_db),
):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    documents = db.list_documents(session_id)
    if not db.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")

    settings = get_settings()
    for document in documents:
        for suffix in (".pdf", ".txt", ".md"):
            path = Path(settings.upload_dir) / f"{document['id']}{suffix}"
            try:
                path.unlink(missing_ok=True)
            except OSError:
                # The session and its derived records are already gone; do not fail the request
                # on a stale file lock, but never leave a path that could be served later.
                pass
    return DeleteResourceResponse(deleted=True, id=session_id)


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def dashboard_overview(request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    return db.get_dashboard_overview(owner_id=owner_id)
