from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from app.config import get_settings
from app.db import Database
from app.deps import get_db, get_rag_service
from app.schemas import DocumentUploadResponse
from app.services.rag_service import RAGService
from app.services.security import enforce_rate_limit, get_owner_id, validate_pdf_upload

router = APIRouter(prefix="/api/sessions", tags=["documents"])


@router.post(
    "/{session_id}/documents",
    response_model=DocumentUploadResponse,
    status_code=201,
    dependencies=[Depends(enforce_rate_limit)],
)
async def upload_document(
    session_id: str,
    request: Request,
    file: UploadFile = File(...),
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    settings = get_settings()
    content = await file.read()
    filename = file.filename or "uploaded_notes.pdf"
    validate_pdf_upload(filename, content, settings.max_upload_bytes)

    try:
        doc_id, pages, chunks, embeddings, provider = rag.process_pdf(filename=filename, pdf_bytes=content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    db.save_document_and_chunks(
        document_id=doc_id,
        session_id=session_id,
        filename=filename,
        page_count=len(pages),
        chunks=chunks,
        embeddings=embeddings,
        embedding_provider=provider,
    )

    settings.ensure_dirs()
    upload_path = Path(settings.upload_dir) / f"{doc_id}.pdf"
    upload_path.write_bytes(content)

    return DocumentUploadResponse(
        document_id=doc_id,
        session_id=session_id,
        filename=filename,
        page_count=len(pages),
        chunk_count=len(chunks),
        embedding_provider=provider,
        pages_preview=pages[:5],
    )


@router.get("/{session_id}/documents")
def list_documents(session_id: str, request: Request, db: Database = Depends(get_db)):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"documents": db.list_documents(session_id)}
