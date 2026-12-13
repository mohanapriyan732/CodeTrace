"""Rebuild chunks and embeddings from original material stored in Supabase/local storage.

Use after a database restore if chunk embeddings are missing or the embedding
provider changed. The original PDFs/text remain authoritative.

Dry run by default; pass --apply to update the database.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import Database
from app.deps import get_storage_service
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--session-id", default=None, help="Only rebuild documents in one session.")
    parser.add_argument("--apply", action="store_true", help="Write rebuilt chunks to the database.")
    args = parser.parse_args()

    db = Database()
    storage = get_storage_service()
    rag = RAGService(gemini_client=GeminiClient())

    where = "WHERE storage_key IS NOT NULL"
    params: tuple = ()
    if args.session_id:
        where += " AND session_id = ?"
        params = (args.session_id,)

    with db.connect() as conn:
        documents = [
            dict(row)
            for row in conn.execute(
                f"SELECT id, session_id, filename, storage_key, content_type, source_type FROM documents {where}",
                params,
            ).fetchall()
        ]

    if not documents:
        print("No documents with stored originals were found.")
        return 0

    failures = 0
    for document in documents:
        print(f"[{document['id']}] {document['filename']} ({document['content_type'] or document['source_type']})")
        try:
            data = storage.get(document["storage_key"])
            content_type = document["content_type"] or ""
            if content_type.startswith("application/pdf") or document["source_type"] == "pdf":
                _, _, chunks, embeddings, provider = rag.process_pdf(
                    filename=document["filename"], pdf_bytes=data, document_id=document["id"]
                )
            else:
                _, _, chunks, embeddings, provider = rag.process_text(
                    filename=document["filename"],
                    text=data.decode("utf-8"),
                    document_id=document["id"],
                )
            print(f"  rebuilt {len(chunks)} chunks using {provider}")
            if args.apply:
                db.replace_document_chunks(document["id"], chunks, embeddings, provider)
                print("  database updated")
            else:
                print("  dry run: not written")
        except Exception as exc:  # noqa: BLE001 - report each document and continue
            failures += 1
            print(f"  FAILED: {exc}")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
