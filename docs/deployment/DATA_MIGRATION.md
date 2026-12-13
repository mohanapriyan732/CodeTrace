# SQLite → Supabase PostgreSQL Migration

The migration is manual and non-destructive. The source SQLite file is opened read-only and is never deleted or modified.

## 1. Back up first

```powershell
Copy-Item backend\data\codetrace.db "backend\data\codetrace.backup-$(Get-Date -Format yyyyMMdd-HHmmss).db"
```

Also copy `backend/data/uploads` (or the full upload directory) before switching storage.

## 2. Dry run

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\migrate_sqlite_to_postgres.py `
  --source data\codetrace.db `
  --target-url $env:DATABASE_URL
```

This prints row counts per table and does not connect to or modify PostgreSQL.

## 3. Apply

Ensure the Supabase database is empty or backed up, then:

```powershell
.\.venv\Scripts\python.exe scripts\migrate_sqlite_to_postgres.py `
  --source data\codetrace.db `
  --target-url $env:DATABASE_URL `
  --apply
```

The script:

1. Creates the existing schema through the application's idempotent initializer.
2. Copies tables in dependency order.
3. Uses `ON CONFLICT DO NOTHING`, so it is repeatable.
4. Compares source and target row counts.
5. Checks that child rows reference existing sessions.
6. Reports failures and leaves the source untouched.

## 4. What is preserved

Sessions and ownership, materials metadata, document chunks and embeddings, topics, code submissions, viva questions, answer attempts, concept mastery, study questions/attempts and spaced-repetition records.

Original PDF bytes are **not** inside SQLite. After the database migration, upload them to Supabase Storage or re-upload them through the app; the old Render local uploads may already have been lost. Documents with a null `storage_key` are shown as legacy records.

## 5. Validate after migration

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Then deploy with `DATABASE_URL` and Supabase Storage variables, and manually verify:

- `/health` reports PostgreSQL and Supabase Storage ready.
- An existing session opens with its questions, mastery and reviews.
- A citation still resolves to the correct page/quote.
- Upload a new PDF, restart Render, and confirm it remains.

## 6. Rollback

Keep the SQLite file and uploads untouched. To roll back temporarily, unset `DATABASE_URL` and the Supabase Storage variables and redeploy against local storage. Data written after the migration to PostgreSQL would not be in the old SQLite file, so export it before rolling back.

## 7. If there is no existing user data

Document that in the deployment notes and simply initialize the PostgreSQL schema on first startup. Do not run the copy step against an empty source.
