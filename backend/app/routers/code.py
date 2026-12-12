from fastapi import APIRouter, Depends, HTTPException, Request

from app.db import Database
from app.deps import get_db
from app.schemas import CodeSubmitRequest, CodeSubmitResponse
from app.services.language_detector import detect_code_language, detect_pdf_languages, evaluate_language_mismatch
from app.services.security import get_owner_id

router = APIRouter(prefix="/api/sessions", tags=["code"])


@router.post("/{session_id}/code", response_model=CodeSubmitResponse, status_code=201)
def submit_code(session_id: str, payload: CodeSubmitRequest, request: Request, db: Database = Depends(get_db)):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if not payload.code.strip():
        raise HTTPException(status_code=400, detail="Submitted code cannot be blank.")

    lang = (payload.language or session.programming_language).strip() or session.programming_language
    code_lang = detect_code_language(payload.code)

    # Gather PDF languages from stored detected metadata (persisted on upload).
    pdf_langs = session.detected_programming_languages or []
    # Fallback: derive from chunks text if metadata missing (lightweight scan).
    if not pdf_langs:
        chunks, _, _ = db.get_session_chunks(session_id)
        if chunks:
            sample = "\n".join(c.text for c in chunks[:12])[:12000]
            pdf_langs = detect_pdf_languages(sample)

    mismatch = evaluate_language_mismatch(
        selected_language=lang,
        pdf_languages=pdf_langs,
        code_language=code_lang,
    )

    saved = db.save_code(session_id=session_id, language=lang, code=payload.code)
    return CodeSubmitResponse(
        code_id=saved.code_id,
        session_id=saved.session_id,
        language=saved.language,
        line_count=saved.line_count,
        numbered_preview=saved.numbered_preview,
        created_at=saved.created_at,
        language_mismatch=mismatch,
    )
