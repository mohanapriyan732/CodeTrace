# GitHub Metadata Recommendation

The repository has been renamed to **Noevanta**. These are the final values.

## Repository

- **Name:** `Noevanta`
- **Description:** `Evidence-grounded AI learning platform for any study material: Socratic questions, verified citations, spaced repetition, and a programming viva.`
- **Homepage:** `https://noevanta-frontend-2.vercel.app`
- **Topics:** `ai`, `education`, `edtech`, `llm`, `rag`, `fastapi`, `react`, `spaced-repetition`, `speech-recognition`, `tamil`, `hackathon`

## Manual steps

1. GitHub → repository **Settings** → confirm the name is `Noevanta`.
2. The local remote now points at the renamed repository:
   ```powershell
   git remote set-url origin https://github.com/mohanapriyan732/Noevanta.git
   ```
3. Set the description, homepage and topics in the repository sidebar.
4. Keep the Vercel project and Render service names unchanged unless their URLs are also updated in `frontend/.env` / `ALLOWED_ORIGINS`.
5. Update the README live link only if the Vercel domain changes.

No internal identifiers, database names, routes, or environment variables were changed as part of the rename.
