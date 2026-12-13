import json
import logging

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from app.config import get_settings
from app.db import Database
from app.deps import get_db, get_rag_service, get_storage_service, get_topic_service
from app.schemas import (
    DeleteResourceResponse,
    DetectedMetadata,
    DocumentUploadResponse,
    TextIngestRequest,
)
from app.services.language_detector import detect_pdf_languages, evaluate_language_mismatch
from app.services.rag_service import RAGService
from app.services.security import enforce_rate_limit, get_owner_id, validate_pdf_upload
from app.services.storage_service import StorageError, delete_object_with_retry, material_storage_key
from app.services.topic_service import TopicExtractionService, TopicInitializationError

router = APIRouter(prefix="/api/sessions", tags=["documents"])
logger = logging.getLogger("noevanta.storage")


def _storage_http_error(storage, exc: StorageError, request: Request, operation: str, key: str | None = None):
    bucket = getattr(storage, "bucket", None)
    filename = (key or "").rsplit("/", 1)[-1] or None
    endpoint = (
        f"/storage/v1/object/{bucket}/users/***/materials/***/{filename or '***'}"
        if bucket
        else None
    )
    logger.warning(
        json.dumps(
            {
                "event": "storage_failure",
                "operation": operation,
                "backend": getattr(storage, "backend", "unknown"),
                "bucket": bucket,
                "endpoint": endpoint,
                "status": exc.status_code,
                "code": exc.code,
                "request_id": getattr(request.state, "request_id", None),
            }
        )
    )

    if exc.code == "bucket-not-found":
        detail = (
            f"The Noevanta storage bucket '{bucket}' was not found in the configured Supabase project. "
            "Please verify the backend storage configuration."
        )
        status = 503
    elif exc.code == "object-path-not-found":
        detail = (
            "The configured storage location could not be found. "
            "Please verify SUPABASE_URL is the Supabase project URL and the bucket name is correct."
        )
        status = 503
    elif exc.code == "permission":
        detail = "Storage access was denied. Please verify the server-side Supabase credentials."
        status = 503
    elif exc.code in {"timeout", "unavailable"}:
        detail = "Storage is temporarily unavailable. Please retry in a moment."
        status = 503
    elif exc.code == "too-large":
        detail = "The uploaded file is too large for the configured storage."
        status = 413
    else:
        detail = "Your material could not be stored. Please try again later or use Paste text."
        status = 503
    return HTTPException(status_code=status, detail=detail)


def _store_material(
    *,
    db: Database,
    topics_service: TopicExtractionService,
    session,
    doc_id: str,
    filename: str,
    pages,
    chunks,
    embeddings,
    provider: str,
    source_type: str,
    storage_key: str,
    content_type: str,
    size_bytes: int,
) -> tuple[DocumentUploadResponse, object | None]:
    full_text = "\n".join(p.text for p in pages[:30])[:20000]
    pdf_langs = detect_pdf_languages(full_text)

    # Extract first, persist second. A crash or timeout during extraction must
    # leave the session untouched instead of committing a document with no topics.
    try:
        extracted = topics_service.extract_topics(filename, pages, session.feedback_language)
    except ValueError as exc:
        raise TopicInitializationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surfaced as a clean 502 by the route
        raise TopicInitializationError(
            "Topics could not be extracted from this material. Nothing was saved; please retry."
        ) from exc
    if not extracted.get("topics"):
        raise TopicInitializationError(
            "No topics could be extracted from this material. Nothing was saved; please retry."
        )

    subject = extracted["subject"]
    confidence = extracted["confidence"]
    first_topic = extracted["topics"][0]
    assignment = first_topic["title"]
    concepts: list[str] = []
    for topic in extracted["topics"]:
        for concept in topic.get("concepts") or []:
            if concept not in concepts:
                concepts.append(concept)
    concepts = concepts[:10]

    saved_topics = db.save_document_chunks_and_topics(
        document_id=doc_id,
        session_id=session.id,
        filename=filename,
        page_count=len(pages),
        chunks=chunks,
        embeddings=embeddings,
        embedding_provider=provider,
        source_type=source_type,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=size_bytes,
        document_title=filename,
        subject=subject,
        topics=extracted["topics"],
        source=extracted["source"],
        confidence=confidence,
    )

    notes: list[str] = []
    if extracted["source"] == "heuristic":
        notes.append("Topics were extracted with a local heuristic; review and edit them if needed.")

    # Secondary metadata must not turn a fully committed material into a failed
    # upload (which would tempt the learner to upload the same PDF again).
    try:
        db.update_session_detected_metadata(
            session.id,
            detected_subject=subject,
            detected_assignment=assignment,
            detected_programming_languages=pdf_langs,
            detected_concepts=concepts,
            detection_confidence=confidence,
        )
    except Exception:  # noqa: BLE001 - topic map is already safely committed
        logger.exception("Could not persist detected metadata for session %s", session.id)

    mismatch = evaluate_language_mismatch(
        selected_language=session.programming_language,
        pdf_languages=pdf_langs,
        code_language=None,
    )
    updated_session = db.get_session(session.id)
    response = DocumentUploadResponse(
        document_id=doc_id,
        session_id=session.id,
        filename=filename,
        page_count=len(pages),
        chunk_count=len(chunks),
        topic_count=len(saved_topics),
        embedding_provider=provider,
        pages_preview=pages[:5],
        detected_metadata=DetectedMetadata(
            subject=subject,
            assignment=assignment,
            programming_languages=pdf_langs,
            concepts=concepts,
            confidence=confidence,
            notes=notes,
        ),
        language_mismatch=mismatch,
        session=updated_session,
    )
    return response, extracted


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
    topics_service: TopicExtractionService = Depends(get_topic_service),
    storage=Depends(get_storage_service),
):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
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

    storage_key = material_storage_key(owner_id, doc_id, filename)
    try:
        storage.put(storage_key, content, content_type="application/pdf")
    except StorageError as exc:
        raise _storage_http_error(storage, exc, request, "upload_pdf", storage_key) from exc

    try:
        response, _ = _store_material(
            db=db,
            topics_service=topics_service,
            session=session,
            doc_id=doc_id,
            filename=filename,
            pages=pages,
            chunks=chunks,
            embeddings=embeddings,
            provider=provider,
            source_type="pdf",
            storage_key=storage_key,
            content_type="application/pdf",
            size_bytes=len(content),
        )
    except TopicInitializationError as exc:
        try:
            storage.delete(storage_key)
        except StorageError:
            pass
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception:
        try:
            storage.delete(storage_key)
        except StorageError:
            pass
        raise
    return response


@router.post(
    "/{session_id}/documents/text",
    response_model=DocumentUploadResponse,
    status_code=201,
    dependencies=[Depends(enforce_rate_limit)],
)
def ingest_text_material(
    session_id: str,
    payload: TextIngestRequest,
    request: Request,
    db: Database = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
    topics_service: TopicExtractionService = Depends(get_topic_service),
    storage=Depends(get_storage_service),
):
    owner_id = get_owner_id(request)
    session = db.get_session(session_id, owner_id=owner_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    filename = payload.title.strip() or "Pasted study notes"
    try:
        doc_id, pages, chunks, embeddings, provider = rag.process_text(filename=filename, text=payload.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    encoded = payload.text.encode("utf-8")
    object_name = filename if filename.lower().endswith((".txt", ".md")) else f"{filename}.txt"
    storage_key = material_storage_key(owner_id, doc_id, object_name)
    try:
        storage.put(storage_key, encoded, content_type="text/plain; charset=utf-8")
    except StorageError as exc:
        # Pasted text is already persisted in the database/chunks; Storage is an
        # optional original-copy backup and must not block this workflow.
        logger.warning(
            json.dumps(
                {
                    "event": "storage_optional_failure",
                    "operation": "upload_text_original",
                    "bucket": getattr(storage, "bucket", None),
                    "status": exc.status_code,
                    "code": exc.code,
                    "request_id": getattr(request.state, "request_id", None),
                }
            )
        )
        storage_key = None

    try:
        response, _ = _store_material(
            db=db,
            topics_service=topics_service,
            session=session,
            doc_id=doc_id,
            filename=filename,
            pages=pages,
            chunks=chunks,
            embeddings=embeddings,
            provider=provider,
            source_type="text",
            storage_key=storage_key,
            content_type="text/plain; charset=utf-8",
            size_bytes=len(encoded),
        )
    except TopicInitializationError as exc:
        if storage_key:
            try:
                storage.delete(storage_key)
            except StorageError:
                pass
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception:
        if storage_key:
            try:
                storage.delete(storage_key)
            except StorageError:
                pass
        raise
    return response


@router.get("/{session_id}/documents")
def list_documents(session_id: str, request: Request, db: Database = Depends(get_db)):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"documents": db.list_documents(session_id)}


@router.delete("/{session_id}/documents/{document_id}", response_model=DeleteResourceResponse)
def delete_document(
    session_id: str,
    document_id: str,
    request: Request,
    db: Database = Depends(get_db),
    storage=Depends(get_storage_service),
):
    session = db.get_session(session_id, owner_id=get_owner_id(request))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    document = db.get_document(session_id, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found in this session.")

    # Remove the stored object before the database record. If deletion fails,
    # the material record stays valid instead of pointing at missing bytes.
    try:
        delete_object_with_retry(storage, document.get("storage_key") or "")
    except StorageError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    deleted = db.delete_document(session_id, document_id)
    if not deleted:
        raise HTTPException(
            status_code=500,
            detail="Stored material was removed but the database record could not be deleted. Contact support.",
        )

    # Backward compatibility for pre-Supabase local uploads that had no storage key.
    if not document.get("storage_key") and getattr(storage, "backend", "") == "local":
        from pathlib import Path

        settings = get_settings()
        for suffix in (".pdf", ".txt", ".md"):
            Path(settings.upload_dir, f"{document_id}{suffix}").unlink(missing_ok=True)

    return DeleteResourceResponse(deleted=True, id=document_id)
