# AGENTS.md — PromptDiff

## Scope & Boundaries
- Modify only files inside `frontend/`. Do not edit `backend/` or database schemas.
- Stack: Vite 6 + React + TypeScript + Tailwind CSS v4 (`@tailwindcss/vite` in `vite.config.ts`, `@import "tailwindcss";` in `src/index.css`) on `http://localhost:3000`.
- Read the backend URL exclusively via `import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"`. Never use `process.env`.
- Keep `src/components/DiffViewer.tsx` exporting both `DiffView` and `DiffViewer`.

## Preserved Backend Contracts
- `POST /api/runs/compare` (SSE stream) -> body `{ variables: Record<string, string>, slot_a: SlotConfig, slot_b: SlotConfig }`
- SSE events: `meta` (`{ comparison_group_id }`), `chunk` (`{ slot: "A" | "B", text }`), `slot_done` (`{ slot, run }`), `slot_error` (`{ slot, run }`), `complete` (`{ comparison_group_id }`)
- `GET /api/runs?limit=60`, `PATCH /api/runs/{runId}/winner`, `GET /api/prompts`, `POST /api/prompts`, `POST /api/prompts/{promptId}/versions`

## Verification
- Run `npm run build` inside `frontend/` after edits and resolve any TypeScript or Vite bundling errors before finishing.
