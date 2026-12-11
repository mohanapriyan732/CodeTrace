from fastapi import APIRouter, Depends, HTTPException, Request

from app.db import Database
from app.deps import get_db
from app.schemas import CodeSubmitRequest, CodeSubmitResponse
from app.services.security import get_owner_id

router = APIRouter(prefix="/api/sessions", tags=["code"])


@router.post("/{session_id}/code", response_model=CodeSubmitResponse, status_code=201)
def submit_code(session_id: str, payload: CodeSubmitRequest, request: Request, db: Database = Depends(get_db)):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if not payload.code.strip():
        raise HTTPException(status_code=400, detail="Submitted code cannot be blank.")

    lang = (payload.language or session.programming_language).strip()
    return db.save_code(session_id=session_id, language=lang, code=payload.code)
