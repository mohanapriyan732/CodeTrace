import hashlib
import re
import uuid

import numpy as np
import pymupdf

from app.schemas import (
    DocumentChunk,
    ExtractedPage,
    Language,
    RetrievedChunk,
    VerifiedCitation,
)
from app.services.gemini_client import GeminiClient

LOCAL_EMBED_DIM = 384
MIN_RELEVANCE_SCORE = 0.16


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_]+|[\u0B80-\u0BFF]+", text.lower())


_LEXICAL_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "are", "was", "were",
    "have", "has", "had", "not", "but", "you", "your", "can", "will", "which", "when",
    "what", "why", "how", "does", "did", "is", "of", "in", "on", "to", "a", "an", "it",
    "do", "explain", "describe", "tell", "me", "about", "there", "their", "they", "we",
}


def _content_tokens(text: str) -> set[str]:
    return {t for t in _tokenize(text) if t not in _LEXICAL_STOPWORDS and len(t) > 1}


def local_embed_text(text: str, dim: int = LOCAL_EMBED_DIM) -> np.ndarray:
    """Deterministic lightweight hashed word + char-trigram vector (L2-normalized)."""
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _tokenize(text)
    if not tokens:
        return vec

    for tok in tokens:
        h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).hexdigest(), 16)
        vec[h % dim] += 1.5
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                tri = tok[i : i + 3]
                th = int(hashlib.blake2b(tri.encode("utf-8"), digest_size=8).hexdigest(), 16)
                vec[th % dim] += 0.5

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec


def extract_pdf_pages(pdf_bytes: bytes) -> list[ExtractedPage]:
    """Extract text per page using PyMuPDF while preserving exact 1-based page numbers."""
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not open PDF document: {exc}") from exc

    pages: list[ExtractedPage] = []
    try:
        for idx in range(len(doc)):
            page = doc[idx]
            text = (page.get_text("text") or "").strip()
            if text:
                pages.append(ExtractedPage(page_number=idx + 1, text=text))
    finally:
        doc.close()

    if not pages:
        raise ValueError("No extractable text found in the PDF. Scanned image-only PDFs are not supported without OCR.")
    return pages


def chunk_pages(
    pages: list[ExtractedPage],
    document_id: str,
    document_name: str,
    chunk_size: int = 700,
    overlap: int = 120,
) -> list[DocumentChunk]:
    """Chunk each page independently so every chunk preserves a single exact page_number."""
    chunks: list[DocumentChunk] = []
    global_idx = 0

    for page in pages:
        text = re.sub(r"\s+\n", "\n", page.text).strip()
        if not text:
            continue

        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            if end < text_len:
                # Prefer breaking at newline or sentence/word boundary
                boundary = max(
                    text.rfind("\n", start + chunk_size // 2, end),
                    text.rfind(". ", start + chunk_size // 2, end),
                    text.rfind(" ", start + chunk_size // 2, end),
                )
                if boundary > start:
                    end = boundary + 1

            segment = text[start:end].strip()
            if segment:
                chunk_id = f"{document_id}_p{page.page_number}_c{global_idx}"
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        document_id=document_id,
                        document_name=document_name,
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=segment,
                        char_count=len(segment),
                    )
                )
                global_idx += 1

            if end >= text_len:
                break
            start = max(end - overlap, start + 1)

    return chunks


class RAGService:
    def __init__(self, gemini_client: GeminiClient | None = None) -> None:
        self.gemini_client = gemini_client or GeminiClient()

    def build_embeddings(
        self,
        texts: list[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
        force_local: bool = False,
    ) -> tuple[np.ndarray, str]:
        if not force_local and self.gemini_client.is_configured:
            gemini_vecs = self.gemini_client.embed_texts(texts, task_type=task_type)
            if gemini_vecs and len(gemini_vecs) == len(texts):
                arr = np.array(gemini_vecs, dtype=np.float32)
                norms = np.linalg.norm(arr, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                return arr / norms, "gemini"

        arr = np.vstack([local_embed_text(t) for t in texts]).astype(np.float32)
        return arr, "local-tfidf-ngram"

    def retrieve(
        self,
        query: str,
        chunks: list[DocumentChunk],
        chunk_embeddings: np.ndarray | None = None,
        embedding_provider: str = "local-tfidf-ngram",
        top_k: int = 4,
    ) -> list[RetrievedChunk]:
        if not chunks or not query.strip():
            return []

        use_local = embedding_provider != "gemini"
        if chunk_embeddings is None or len(chunk_embeddings) != len(chunks):
            chunk_embeddings, embedding_provider = self.build_embeddings(
                [c.text for c in chunks],
                task_type="RETRIEVAL_DOCUMENT",
                force_local=use_local,
            )

        query_vec, _query_provider = self.build_embeddings(
            [query],
            task_type="RETRIEVAL_QUERY",
            force_local=(embedding_provider != "gemini"),
        )
        if query_vec.shape[1] != chunk_embeddings.shape[1]:
            chunk_embeddings, _ = self.build_embeddings([c.text for c in chunks], force_local=True)
            query_vec, _ = self.build_embeddings([query], force_local=True)

        # Exact L2-normalized inner-product (cosine) vector search using NumPy
        scores_vec = chunk_embeddings.astype(np.float32) @ query_vec[0].astype(np.float32)
        # Widen the candidate pool so a lexically relevant chunk is not excluded by cosine alone.
        search_k = min(len(chunks), max(top_k * 4, top_k))
        top_indices = np.argsort(-scores_vec)[:search_k]
        similarities = scores_vec[top_indices]

        query_tokens = _content_tokens(query) or set(_tokenize(query))
        scored: list[RetrievedChunk] = []
        for sim, idx in zip(similarities, top_indices):
            idx_int = int(idx)
            if idx_int < 0 or idx_int >= len(chunks):
                continue
            chunk = chunks[idx_int]
            chunk_tokens = _content_tokens(chunk.text)
            # Coverage: how much of the question's meaningful vocabulary the chunk contains.
            coverage = (
                len(query_tokens & chunk_tokens) / max(1, len(query_tokens))
                if query_tokens
                else 0.0
            )
            combined_score = float(0.65 * max(0.0, float(sim)) + 0.35 * coverage)
            scored.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    document_name=chunk.document_name,
                    page_number=chunk.page_number,
                    text=chunk.text,
                    score=round(combined_score, 4),
                )
            )

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    @staticmethod
    def _best_matching_excerpt(quote: str, chunk_text: str) -> tuple[str, bool]:
        """Verify quote is grounded in chunk_text, returning a real excerpt if found or chunk snippet."""
        normalized_chunk = re.sub(r"\s+", " ", chunk_text).strip()
        normalized_quote = re.sub(r"\s+", " ", (quote or "")).strip()
        if (
            normalized_quote
            and len(normalized_quote) >= 12
            and normalized_quote.lower() in normalized_chunk.lower()
        ):
            return normalized_quote, True
        # Fall back to first sentence/excerpt from actual chunk text
        fallback = normalized_chunk[:220] + ("..." if len(normalized_chunk) > 220 else "")
        return fallback, False

    @staticmethod
    def verify_citation(
        cited_chunk_id: str | None,
        cited_page_number: int | None,
        source_quote: str,
        retrieved_chunks: list[RetrievedChunk],
        language: Language = Language.EN,
        min_score: float = MIN_RELEVANCE_SCORE,
    ) -> VerifiedCitation:
        relevant = [c for c in retrieved_chunks if c.score >= min_score]
        if not relevant:
            msg = (
                "இந்த கருத்து பதிவேற்றிய குறிப்புகளில் இல்லை."
                if language == Language.TA
                else "Not covered in the uploaded study material."
            )
            return VerifiedCitation(
                document_id=None,
                document_name=None,
                chunk_id=None,
                page_number=None,
                quote="",
                verified=False,
                covered_in_notes=False,
                note=msg,
            )

        by_id: dict[str, RetrievedChunk] = {c.chunk_id: c for c in relevant}
        matched_chunk = by_id.get(cited_chunk_id or "")

        if matched_chunk is None:
            # Reject fabricated chunk IDs instead of silently trusting wrong page numbers.
            # A citation is only shown as covered when a real quote was verified.
            if cited_chunk_id or cited_page_number:
                return VerifiedCitation(
                    document_id=None,
                    document_name=None,
                    chunk_id=None,
                    page_number=None,
                    quote="",
                    verified=False,
                    covered_in_notes=False,
                    note=(
                        "AI மேற்கோள் நிராகரிக்கப்பட்டது: அந்தப் பகுதி பதிவேற்றிய குறிப்புகளில் கிடைக்கவில்லை."
                        if language == Language.TA
                        else "Unverified AI citation rejected: that chunk/page was not found in your uploaded material."
                    ),
                )
            top = relevant[0]
            excerpt, quote_matched = RAGService._best_matching_excerpt(source_quote, top.text)
            return VerifiedCitation(
                document_id=top.document_id,
                document_name=top.document_name,
                chunk_id=top.chunk_id,
                page_number=top.page_number,
                quote=excerpt if quote_matched else "",
                verified=quote_matched,
                covered_in_notes=quote_matched,
                note=(
                    None
                    if quote_matched
                    else "No exact source quote was found, so this citation is not marked as covered."
                ),
            )

        if cited_page_number is not None and cited_page_number != matched_chunk.page_number:
            return VerifiedCitation(
                document_id=matched_chunk.document_id,
                document_name=matched_chunk.document_name,
                chunk_id=matched_chunk.chunk_id,
                page_number=matched_chunk.page_number,
                quote=matched_chunk.text[:220],
                verified=False,
                covered_in_notes=False,
                note=(
                    f"பக்க எண் திருத்தப்பட்டது: AI பக்கம் {cited_page_number} எனக் கூறியது, ஆனால் உண்மையான பக்கம் {matched_chunk.page_number}."
                    if language == Language.TA
                    else f"Page mismatch corrected: AI cited p.{cited_page_number}, verified chunk is on p.{matched_chunk.page_number}."
                ),
            )

        excerpt, quote_matched = RAGService._best_matching_excerpt(source_quote, matched_chunk.text)
        note = None
        if not quote_matched:
            note = (
                "AI மேற்கோள் உரை நேரடியாக பொருந்தவில்லை."
                if language == Language.TA
                else "The AI citation did not exactly match verified text on the cited page."
            )
        return VerifiedCitation(
            document_id=matched_chunk.document_id,
            document_name=matched_chunk.document_name,
            chunk_id=matched_chunk.chunk_id,
            page_number=matched_chunk.page_number,
            quote=excerpt if quote_matched else "",
            verified=quote_matched,
            covered_in_notes=quote_matched,
            note=note,
        )

    @staticmethod
    def verify_claim_citation(
        citation: VerifiedCitation | None,
        retrieved_chunks: list[RetrievedChunk],
        language: Language = Language.EN,
    ) -> VerifiedCitation | None:
        """Server-side firewall for claim citations.

        The LLM's own `verified` flag is ignored. A claim citation is accepted only
        when its chunk exists in the retrieved evidence and its quote is an exact
        (whitespace-normalized) substring of that chunk text.
        """
        if not citation or not citation.chunk_id or not (citation.quote or "").strip():
            return None
        verified = RAGService.verify_citation(
            cited_chunk_id=citation.chunk_id,
            cited_page_number=citation.page_number,
            source_quote=citation.quote,
            retrieved_chunks=retrieved_chunks,
            language=language,
        )
        return verified if verified.verified else None

    def process_text(
        self,
        filename: str,
        text: str,
        document_id: str | None = None,
    ) -> tuple[str, list[ExtractedPage], list[DocumentChunk], np.ndarray, str]:
        cleaned = (text or "").replace("\x00", "").strip()
        if len(cleaned) < 40:
            raise ValueError("Pasted study notes are too short. Provide at least a few sentences.")
        doc_id = document_id or str(uuid.uuid4())[:12]
        # Preserve source order by grouping paragraphs into stable pseudo-pages.
        blocks = [b.strip() for b in re.split(r"\n\s*\n", cleaned) if b.strip()]
        pages: list[ExtractedPage] = []
        current = ""
        page_number = 1
        for block in blocks:
            candidate = f"{current}\n\n{block}".strip() if current else block
            if current and len(candidate) > 2600:
                pages.append(ExtractedPage(page_number=page_number, text=current))
                page_number += 1
                current = block
            else:
                current = candidate
        if current:
            pages.append(ExtractedPage(page_number=page_number, text=current))
        if not pages:
            pages = [ExtractedPage(page_number=1, text=cleaned[:12000])]
        chunks = chunk_pages(pages, document_id=doc_id, document_name=filename)
        if not chunks:
            raise ValueError("Could not split the pasted text into usable study chunks.")
        embeddings, provider = self.build_embeddings([c.text for c in chunks], task_type="RETRIEVAL_DOCUMENT")
        return doc_id, pages, chunks, embeddings, provider

    def process_pdf(
        self,
        filename: str,
        pdf_bytes: bytes,
        document_id: str | None = None,
    ) -> tuple[str, list[ExtractedPage], list[DocumentChunk], np.ndarray, str]:
        doc_id = document_id or str(uuid.uuid4())[:12]
        pages = extract_pdf_pages(pdf_bytes)
        chunks = chunk_pages(pages, document_id=doc_id, document_name=filename)
        embeddings, provider = self.build_embeddings([c.text for c in chunks], task_type="RETRIEVAL_DOCUMENT")
        return doc_id, pages, chunks, embeddings, provider
