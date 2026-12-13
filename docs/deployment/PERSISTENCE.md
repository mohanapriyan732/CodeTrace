# Persistence Architecture

## Before

| Data | Location | Survives Render restart? |
|---|---|---|
| Sessions, materials, chunks, embeddings, mastery, reviews | `./data/codetrace.db` (SQLite) | No on Render free tier |
| Uploaded PDFs and pasted originals | `./data/uploads` | No on Render free tier |
| Retrieval vectors | JSON rows in `document_chunks` | Only if the database survives |
| Browser learning state | Owner cookie + active session id | Cookie only |

There was no Chroma or external vector database in the actual code.

## After

| Data | Location | Survives Render restart? |
|---|---|---|
| Relational data | PostgreSQL (`DATABASE_URL`), recommended Supabase | Yes, subject to Supabase availability/quota |
| Original PDFs/text | Private Supabase Storage bucket | Yes, subject to Supabase availability/quota |
| Chunks and embeddings | PostgreSQL `document_chunks.embedding_json` | Yes |
| Local development | SQLite + `./data/uploads` by default | Local machine only |

SQLite remains the default when `DATABASE_URL` is empty, so existing tests and offline development do not require Supabase.

## Environment variables

```env
# Production database (server-side only)
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
DATABASE_POOL_SIZE=5
DATABASE_TIMEOUT_SECONDS=10

# Private material storage (server-side only)
SUPABASE_URL=https://PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=SERVER_SIDE_SERVICE_ROLE_KEY
SUPABASE_STORAGE_BUCKET=noevanta-materials
SUPABASE_TIMEOUT_SECONDS=20
```

Never put these in `VITE_*` variables or the frontend build.

## Connection mode

For a long-lived FastAPI service on Render, use Supabase's **session pooler/direct PostgreSQL** connection. If the shared transaction pooler (port 6543) is used, the driver runs with `prepare_threshold=None`, disabling prepared statements for pgbouncer compatibility. Include the SSL mode required by the Supabase connection string.

## Health checks

`GET /health` now reports:

```json
{
  "database_ready": true,
  "database_backend": "postgresql",
  "storage_ready": true,
  "storage_backend": "supabase"
}
```

A temporary Supabase outage returns `database_ready` or `storage_ready` as false without crashing the backend process.

## Vector persistence and recovery

- There is no separate vector store. Retrieval uses the chunk rows and their stored embedding JSON in PostgreSQL.
- If PostgreSQL is restored, retrieval works without re-uploading material.
- If chunks/embeddings are lost but the original file remains, run:
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe scripts\rebuild_embeddings.py            # dry run
  .\.venv\Scripts\python.exe scripts\rebuild_embeddings.py --apply    # update chunks
  ```
- The original PDF/text is the authoritative source; embeddings are reproducible.

## Verified vs required manual verification

- **Automated locally:** SQLite remains the test database; storage adapter tests use local disk and mocked Supabase HTTP; a restart simulation reopens the same SQLite file and local storage and verifies session, chunks, question, mastery, review and original text.
- **Not verified here:** a real Supabase PostgreSQL connection, a real private Storage bucket, and a Render restart. No Supabase credentials were available in this environment.
- **Manual verification required:** complete the steps in `SUPABASE_SETUP.md`, deploy, upload a material, restart the Render service, and confirm `/health` plus the same session/material/review are present.

## Free-tier limits

Supabase free projects have storage/database limits, may pause after inactivity, and are not unlimited. Keep uploads under the existing 10 MB limit, avoid duplicate uploads, remove unused sessions, and monitor usage. The app never upgrades a plan automatically.
