# PromptDiff

Separated **FastAPI + SQLAlchemy** backend and **React + Vite + TypeScript** frontend for side-by-side prompt diffing, version management, template variable inspection, and LLM output comparison.

## Structure

- `backend/` — Standalone FastAPI API service (`http://127.0.0.1:8000`)
- `frontend/` — Standalone React + Vite UI (`http://localhost:3000`)

## Running Backend (`promptdiff/backend`)

1. Edit `backend/.env` if using PostgreSQL (`DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/promptdiff`) or add `GEMINI_API_KEY` / `OPENAI_API_KEY` (optional; a deterministic mock simulator works out of the box).
2. Start the server:
   - `.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000`
3. Run tests:
   - `.\.venv\Scripts\pytest.exe -v`

## Running Frontend (`promptdiff/frontend`)

1. Start the UI on port 3000:
   - `npm run dev`
2. Build for production:
   - `npm run build`
