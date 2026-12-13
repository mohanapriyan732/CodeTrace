# Persistence Verification

**Status:** Local restart simulation PASSED. Production restart survival is **UNVERIFIED**.

Production was not restarted, and no production data was read, changed, or deleted.

## What was inspected

- Render service definition: `codetrace-api`, Python, root directory `backend`, health check `/health`.
- Production configuration requires `DATABASE_URL` (PostgreSQL) and Supabase Storage credentials.
- The database layer supports PostgreSQL through `DATABASE_URL`; local tests use SQLite.
- Material storage uses Supabase Storage when configured; local tests use `LocalStorage`.
- Owner identity is an HttpOnly `codetrace_owner_id` cookie with a 7-day `max_age`.

## Verification matrix

| Item | Result | Evidence |
|---|---|---|
| PostgreSQL connection | **NOT VERIFIED this sprint** | No production credentials or restart were used. |
| Supabase Storage connection | **NOT VERIFIED this sprint** | No production bucket was accessed. |
| Data surviving a backend restart | **VERIFIED locally** | `backend/tests/test_persistence_recovery.py` |
| Same owner can reopen the session | **VERIFIED locally** | Restarted `Database` reads the session with `owner_id="owner-1"`. |
| Original uploaded file retrievable | **VERIFIED locally** | Restarted `LocalStorage.get(storage_key)` returns the original material. |
| Production restart survival | **NOT VERIFIED** | Restarting Render during an active hackathon submission could disrupt the live app. |

## Local restart-simulation result

Command:

```powershell
cd C:\Users\abina\OneDrive\Desktop\projects\CodeTrace\backend
& ".\.venv\Scripts\python.exe" -m pytest tests/test_persistence_recovery.py -q -p no:cacheprovider --tb=short
```

Result:

```
1 passed in 2.18s
```

The test creates a session, document, chunks, study question, attempt, mastery record and spaced-repetition review, stores the original material, then constructs **brand-new `Database` and `LocalStorage` objects over the same paths** to simulate a process restart. It asserts that the session, chunks, question, mastery score, review record and original file are all still readable. It also rebuilds chunks from the stored original as a recovery path.

## Why production was not restarted

The user explicitly prioritised preserving the deployed app, submitted hackathon state and existing user data. A Render restart during the submission window could interrupt the live app, and there is no clearly labelled throwaway production session available to test. Therefore production restart survival remains unverified rather than claimed.

## Limitations

- The local restart simulation uses SQLite and local disk storage, not PostgreSQL and Supabase Storage.
- It proves the application's persistence/recovery logic across a fresh process, not the managed services' durability.
- `/health` alone was **not** used as evidence of persistence.
- No migrations, database resets, bucket changes, or production environment changes were made.
