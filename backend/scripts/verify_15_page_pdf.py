"""Real end-to-end verification of a 15+ page PDF through the Noevanta API.

Uses a temporary SQLite database and upload directory. The configured AI
provider is the real one from backend/.env; no production database or storage
is touched.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

pdf_path = Path(sys.argv[1]).resolve()
root = Path(sys.argv[2]).resolve()
db_path = root / "verification.db"
upload_dir = root / "uploads"
os.environ["DATABASE_PATH"] = str(db_path)
os.environ["UPLOAD_DIR"] = str(upload_dir)
os.environ["ENVIRONMENT"] = "development"

import pymupdf  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402

result = {
    "pdf": str(pdf_path),
    "environment": "local TestClient, temporary SQLite + local storage, real configured AI provider",
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
}
failures = []

doc = pymupdf.open(pdf_path)
page_texts = [p.get_text() for p in doc]
result["page_count"] = doc.page_count
result["text_chars"] = sum(len(t) for t in page_texts)
doc.close()
if result["page_count"] < 15:
    failures.append(f"page count {result['page_count']} < 15")

client = TestClient(create_app())

start = time.monotonic()
created = client.post(
    "/api/sessions",
    json={
        "subject": "Biology",
        "assignment": "Microbes in space",
        "programming_language": "unspecified",
        "feedback_language": "en",
    },
)
result["create_session"] = {"status": created.status_code, "seconds": round(time.monotonic() - start, 2)}
if created.status_code != 201:
    result["failures"] = failures + [f"create session: {created.text[:500]}"]
    print(json.dumps(result, indent=2))
    raise SystemExit(1)
session_id = created.json()["id"]
result["session_id"] = session_id

start = time.monotonic()
with pdf_path.open("rb") as fh:
    uploaded = client.post(
        f"/api/sessions/{session_id}/documents",
        files={"file": (pdf_path.name, fh, "application/pdf")},
    )
result["upload_seconds"] = round(time.monotonic() - start, 2)
result["upload_status"] = uploaded.status_code
if uploaded.status_code != 201:
    result["upload_error"] = uploaded.text[:1000]
    failures.append(f"upload failed: {uploaded.status_code}")
    result["failures"] = failures
    print(json.dumps(result, indent=2))
    raise SystemExit(1)
upload = uploaded.json()
result["upload"] = {
    "document_id": upload.get("document_id"),
    "filename": upload.get("filename"),
    "page_count": upload.get("page_count"),
    "chunk_count": upload.get("chunk_count"),
    "topic_count": upload.get("topic_count"),
    "embedding_provider": upload.get("embedding_provider"),
    "detected_subject": (upload.get("detected_metadata") or {}).get("subject"),
    "detected_confidence": (upload.get("detected_metadata") or {}).get("confidence"),
    "notes": (upload.get("detected_metadata") or {}).get("notes"),
}

topics_resp = client.get(f"/api/sessions/{session_id}/study/topics")
result["topics_status_code"] = topics_resp.status_code
topics_body = topics_resp.json()
topics = topics_body.get("topics", [])
result["topic_status"] = topics_body.get("topic_status")
result["topics"] = [
    {
        "topic_id": t["topic_id"],
        "title": t["title"],
        "page_start": t["page_start"],
        "page_end": t["page_end"],
        "concepts": t.get("concepts", []),
        "confidence": t.get("confidence"),
        "source": t.get("source"),
    }
    for t in topics
]
if not topics:
    failures.append("no topics extracted")
for t in topics:
    ps, pe = t.get("page_start"), t.get("page_end")
    if not isinstance(ps, int) or not isinstance(pe, int) or ps < 1 or pe < ps or pe > result["page_count"]:
        failures.append(f"invalid page range for {t.get('title')!r}: {ps}-{pe}")

question = citation = None
if topics:
    # Deliberately use the last topic: it is the least likely to be the first,
    # most obvious section of the document.
    target = topics[-1]
    result["target_topic"] = target["title"]
    start = time.monotonic()
    gen = client.post(
        f"/api/sessions/{session_id}/study/generate",
        json={"topic_id": target["topic_id"], "question_type": "why", "language": "en"},
    )
    result["generate_seconds"] = round(time.monotonic() - start, 2)
    result["generate_status"] = gen.status_code
    if gen.status_code != 201:
        result["generate_error"] = gen.text[:1000]
        failures.append(f"question generation failed: {gen.status_code}")
    else:
        question = gen.json()
        citation = question.get("citation") or {}
        result["question"] = {
            "question_id": question.get("question_id"),
            "concept_tag": question.get("concept_tag"),
            "question_type": question.get("question_type"),
            "difficulty": question.get("difficulty"),
            "question": question.get("question"),
            "generation_source": question.get("generation_source"),
        }
        result["citation"] = {
            "document_name": citation.get("document_name"),
            "page_number": citation.get("page_number"),
            "quote": citation.get("quote"),
            "verified": citation.get("verified"),
            "chunk_id": citation.get("chunk_id"),
        }
        page_no = citation.get("page_number")
        if not citation.get("verified"):
            failures.append("citation was not verified")
        if not isinstance(page_no, int) or not (1 <= page_no <= result["page_count"]):
            failures.append(f"citation page {page_no!r} outside document")
        elif citation.get("quote"):
            page_norm = re.sub(r"\s+", " ", page_texts[page_no - 1]).strip().lower()
            quote_norm = re.sub(r"\s+", " ", citation["quote"]).strip().lower()
            result["citation_quote_found_on_page"] = quote_norm in page_norm
            if not result["citation_quote_found_on_page"]:
                failures.append(f"citation quote not found verbatim on page {page_no}")

    # Unsupported question must be refused with no invented citation.
    start = time.monotonic()
    ask_bad = client.post(
        f"/api/sessions/{session_id}/study/ask",
        json={"question": "What is the orbital period of the fictional planet Noevanta-9?", "language": "en"},
    )
    result["unsupported_ask_seconds"] = round(time.monotonic() - start, 2)
    result["unsupported_ask_status"] = ask_bad.status_code
    if ask_bad.status_code != 200:
        failures.append(f"unsupported ask failed: {ask_bad.status_code}")
    else:
        bad = ask_bad.json()
        result["unsupported_ask"] = {
            "refused": bad.get("refused"),
            "answer": bad.get("answer"),
            "reason": bad.get("reason"),
            "citation_count": len(bad.get("citations") or []),
            "evidence_coverage": bad.get("evidence_coverage"),
        }
        if not bad.get("refused"):
            failures.append("unsupported question was not refused")
        if bad.get("citations"):
            failures.append("unsupported question returned citations")

    # Supported question should be grounded.
    start = time.monotonic()
    ask_ok = client.post(
        f"/api/sessions/{session_id}/study/ask",
        json={"question": "Where do microbes live on the International Space Station?", "language": "en"},
    )
    result["supported_ask_seconds"] = round(time.monotonic() - start, 2)
    result["supported_ask_status"] = ask_ok.status_code
    if ask_ok.status_code != 200:
        failures.append(f"supported ask failed: {ask_ok.status_code}")
    else:
        ok = ask_ok.json()
        result["supported_ask"] = {
            "refused": ok.get("refused"),
            "answer": ok.get("answer"),
            "citation_count": len(ok.get("citations") or []),
            "citations": [
                {"page_number": c.get("page_number"), "quote": c.get("quote"), "verified": c.get("verified")}
                for c in (ok.get("citations") or [])
            ],
            "evidence_coverage": ok.get("evidence_coverage"),
        }
        if ok.get("refused"):
            failures.append("supported question was refused")
        if not ok.get("citations"):
            failures.append("supported question had no citations")

result["failures"] = failures
result["passed"] = not failures
out = root / "verification_result.json"
out.write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
