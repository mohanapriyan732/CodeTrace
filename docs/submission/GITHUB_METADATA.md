# GitHub Metadata Recommendation

The repository was **not** renamed automatically. These are the recommended manual values.

## Repository

- **Name:** `noevanta`
- **Description:** `Evidence-grounded AI learning platform for any study material: Socratic questions, verified citations, spaced repetition, and a programming viva.`
- **Homepage:** `https://codetrace-frontend-one.vercel.app`
- **Topics:** `ai`, `education`, `edtech`, `llm`, `rag`, `fastapi`, `react`, `spaced-repetition`, `speech-recognition`, `tamil`, `hackathon`

## Manual steps

1. GitHub → repository **Settings** → rename `CodeTrace` to `noevanta`.
2. Update the local remote after the rename:
   ```powershell
   git remote set-url origin https://github.com/mohanapriyan732/noevanta.git
   ```
3. Set the description, homepage and topics in the repository sidebar.
4. Keep the Vercel project and Render service names unchanged unless their URLs are also updated in `frontend/.env` / `ALLOWED_ORIGINS`.
5. Update the README live link only if the Vercel domain changes.

No remote or repository name was changed as part of this work.
