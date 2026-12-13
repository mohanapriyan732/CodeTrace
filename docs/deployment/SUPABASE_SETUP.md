# Supabase Setup (Free Tier)

## 1. Create the project

1. Create a Supabase project on the free plan.
2. Wait for the database and Storage service to become healthy.
3. Keep the project reference and region handy; choose a region close to the Render service.

## 2. Get the PostgreSQL connection string

In **Project Settings → Database → Connection string**, use the connection appropriate for a long-lived server. For Render, prefer the **session pooler/direct** connection over the transaction pooler.

The URL looks like:

```text
postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

Append the SSL mode required by Supabase, normally:

```text
?sslmode=require
```

Do not paste the real URL into the repository, README, screenshots, or frontend `.env`.

## 3. Create a private Storage bucket

1. Open **Storage → New bucket**.
2. Name it `noevanta-materials`.
3. Leave **Public bucket** OFF.
4. Do not create public object policies. The backend uses the service-role key server-side only.

The application stores objects under:

```text
users/{owner_id}/materials/{material_id}/{sanitized_filename}
```

No user-controlled path is accepted, and the frontend never receives the bucket path or the service key.

## 4. Service-role key

Copy the **service_role** key from the project API settings into the Render backend environment. It bypasses row-level security and must never be shipped to Vercel or any browser code.

## 5. Render environment

Set these on the Render web service:

```env
DATABASE_URL=postgresql://...:5432/... ?sslmode=require
DATABASE_POOL_SIZE=5
DATABASE_TIMEOUT_SECONDS=10
SUPABASE_URL=https://PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=SERVER_SIDE_ONLY
SUPABASE_STORAGE_BUCKET=noevanta-materials
SUPABASE_TIMEOUT_SECONDS=20
```

Remove production dependence on `DATABASE_PATH` and `UPLOAD_DIR`. They remain useful for local development only.

## 6. Local development

Local development can stay on SQLite and local uploads (the defaults). To test Supabase locally, put the same variables in `backend/.env`; never commit that file.

## 7. Verification

After deployment:

```powershell
curl https://YOUR-RENDER-API/health
```

Confirm `database_backend` is `postgresql` and `storage_backend` is `supabase`, with both `*_ready` fields true.

Then:

1. Create a session and upload a small PDF.
2. Confirm the material appears under the private bucket prefix.
3. Restart the Render service.
4. Reopen the same session and confirm the material, chunks, mastery and review schedule remain.
5. Delete the material and confirm the storage object is removed.

## 8. Limits and operational care

- Free-tier quotas are finite; monitor database and storage usage in Supabase.
- Remove unused sessions/materials.
- Keep the 10 MB upload limit.
- A paused or unavailable Supabase project is an external outage; the API reports readiness false rather than pretending writes succeeded.
- Do not enable billing-dependent features.
