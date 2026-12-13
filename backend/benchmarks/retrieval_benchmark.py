"""Reproducible retrieval and citation benchmark for Noevanta.

Run from the backend directory:

    .\\.venv\\Scripts\\python.exe benchmarks\\retrieval_benchmark.py

The benchmark uses the deterministic local embedding fallback, so it needs no
API key and produces identical results on every machine. It measures whether the
existing retrieval pipeline finds the page that actually contains the answer,
and whether the citation firewall accepts the exact supporting quote.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.schemas import ExtractedPage
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService, chunk_pages

FIXTURE = Path(__file__).parent / "fixtures" / "retrieval_cases.json"
ASK_MIN_RELEVANCE = 0.2


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def build_index(rag: RAGService, document: dict):
    pages = [ExtractedPage(page_number=p["page"], text=p["text"]) for p in document["pages"]]
    chunks = chunk_pages(pages, document_id=document["id"], document_name=document["name"])
    embeddings, provider = rag.build_embeddings(
        [chunk.text for chunk in chunks],
        task_type="RETRIEVAL_DOCUMENT",
        force_local=True,
    )
    return pages, chunks, embeddings, provider


def run_benchmark(top_k: int = 3) -> dict:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    rag = RAGService(gemini_client=GeminiClient(api_key=""))
    indexes = {doc["id"]: build_index(rag, doc) for doc in data["documents"]}
    document_names = {doc["id"]: doc["name"] for doc in data["documents"]}

    cases: list[dict] = []
    for question in data["questions"]:
        _, chunks, embeddings, provider = indexes[question["document_id"]]
        retrieved = rag.retrieve(
            query=question["question"],
            chunks=chunks,
            chunk_embeddings=embeddings,
            embedding_provider=provider,
            top_k=top_k,
        )
        expected_pages = set(question.get("expected_pages") or [])
        first_relevant_rank = next(
            (rank for rank, chunk in enumerate(retrieved, start=1) if chunk.page_number in expected_pages),
            None,
        )
        top_page = retrieved[0].page_number if retrieved else None
        max_score = round(max((chunk.score for chunk in retrieved), default=0.0), 4)

        verified = False
        verified_page = None
        quote = question.get("expected_quote", "")
        if quote:
            quoted_chunk = next(
                (chunk for chunk in retrieved if normalize(quote) in normalize(chunk.text)),
                None,
            )
            if quoted_chunk:
                citation = rag.verify_citation(
                    cited_chunk_id=quoted_chunk.chunk_id,
                    cited_page_number=quoted_chunk.page_number,
                    source_quote=quote,
                    retrieved_chunks=retrieved,
                )
                verified = bool(citation.verified)
                verified_page = citation.page_number

        refused = None
        if question.get("unsupported"):
            citation = rag.verify_citation(
                cited_chunk_id=None,
                cited_page_number=None,
                source_quote="",
                retrieved_chunks=retrieved,
                min_score=ASK_MIN_RELEVANCE,
            )
            refused = not citation.covered_in_notes

        cases.append(
            {
                "id": question["id"],
                "document": document_names[question["document_id"]],
                "question": question["question"],
                "unsupported": bool(question.get("unsupported")),
                "expected_pages": sorted(expected_pages),
                "retrieved": [
                    {"page": chunk.page_number, "score": chunk.score, "chunk_id": chunk.chunk_id}
                    for chunk in retrieved
                ],
                "recall_at_1": bool(first_relevant_rank == 1),
                "recall_at_k": bool(first_relevant_rank is not None),
                "reciprocal_rank": round(1 / first_relevant_rank, 4) if first_relevant_rank else 0.0,
                "top1_page_accuracy": bool(expected_pages and top_page in expected_pages),
                "max_score": max_score,
                "quote_verified": verified,
                "verified_page": verified_page,
                "refused": refused,
            }
        )

    supported = [case for case in cases if not case["unsupported"]]
    unsupported = [case for case in cases if case["unsupported"]]
    summary = {
        "documents": len(indexes),
        "questions": len(cases),
        "supported_questions": len(supported),
        "unsupported_questions": len(unsupported),
        "recall_at_1": round(sum(c["recall_at_1"] for c in supported) / max(1, len(supported)), 4),
        "recall_at_k": round(sum(c["recall_at_k"] for c in supported) / max(1, len(supported)), 4),
        "mrr": round(sum(c["reciprocal_rank"] for c in supported) / max(1, len(supported)), 4),
        "top1_page_accuracy": round(sum(c["top1_page_accuracy"] for c in supported) / max(1, len(supported)), 4),
        "exact_quote_verification_rate": round(
            sum(c["quote_verified"] for c in supported) / max(1, len(supported)), 4
        ),
        "unsupported_refusal_rate": round(
            sum(bool(c["refused"]) for c in unsupported) / max(1, len(unsupported)), 4
        ),
        "top_k": top_k,
    }
    return {"summary": summary, "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="Print the full result as JSON.")
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()

    result = run_benchmark(top_k=args.top_k)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    for case in result["cases"]:
        marker = "REFUSED" if case["refused"] else ("VERIFIED" if case["quote_verified"] else "MISS")
        print(f"[{marker:8}] {case['id']:24} top1={case['retrieved'][0]['page'] if case['retrieved'] else '-'} "
              f"expected={case['expected_pages']} rr={case['reciprocal_rank']} score={case['max_score']}")
    print()
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
