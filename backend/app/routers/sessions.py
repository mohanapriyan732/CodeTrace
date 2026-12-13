from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.db import Database
from app.deps import get_db, get_storage_service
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
from app.services.storage_service import StorageError, delete_object_with_retry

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
    storage=Depends(get_storage_service),
):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    documents = [db.get_document(session_id, document["id"]) for document in db.list_documents(session_id)]
    documents = [document for document in documents if document]
    for document in documents:
        try:
            delete_object_with_retry(storage, document.get("storage_key") or "")
        except StorageError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    if not db.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")

    # Backward compatibility for pre-Supabase local uploads without storage keys.
    if getattr(storage, "backend", "") == "local":
        from pathlib import Path

        from app.config import get_settings

        settings = get_settings()
        for document in documents:
            if document.get("storage_key"):
                continue
            for suffix in (".pdf", ".txt", ".md"):
                Path(settings.upload_dir, f"{document['id']}{suffix}").unlink(missing_ok=True)

    return DeleteResourceResponse(deleted=True, id=session_id)


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def dashboard_overview(request: Request, db: Database = Depends(get_db)):
    owner_id = get_owner_id(request)
    return db.get_dashboard_overview(owner_id=owner_id)
