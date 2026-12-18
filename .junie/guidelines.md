# FearlessOps — AI Agent Engineering Guidelines

These rules apply to all AI coding agents (JetBrains Junie, JetBrains Air, and IDE assistants) contributing to **FearlessOps**.

## 1. Architecture & Runtime Budget
- **Single-Service Production Footprint**: FastAPI (`backend/app/main.py`) serves both `/api/*` REST endpoints and the compiled React + Vite SPA (`frontend/dist/`) on a single port (`8000`).
- **1 GB RAM Target (`e2-micro`)**: Production runs on a 1 GB RAM Debian host with a single Uvicorn worker (`--workers 1`). Never add heavy offline/training libraries (`pandas`, `lightgbm`, `torch`) or test-only packages (`pytest`, `httpx`) to `backend/requirements-prod.txt`.

## 2. English-Only UI & API Outputs
- Every judge-facing and user-facing string—API responses, macro scouting takeaways, Pool Depletion Alert messages, dual-axis recommendation reason tags, exported Markdown tactical briefs, and frontend UI labels—must be **100% idiomatic English League of Legends esports terminology**.
- Zero CJK characters are permitted in any API output or exported brief (enforced by regex assertions in `backend/tests/test_api.py`).

## 3. State Safety & Idempotency
- Static dataset artifacts under `backend/data/processed/*.json` are **strictly read-only at runtime**. Never mutate or overwrite processed JSON files from API handlers.
- Dynamic telemetry imports (`POST /api/data/import-match`) and demo state updates must remain **purely in-memory and strictly idempotent** (deduplicated by `match_id`, never stacking `sample_games` or duplicating takeaways).
- Calling `GET /api/demo/instant` must always reset temporary in-memory imports and restore the clean baseline state.

## 4. Fearless Draft Invariants
- Never recommend any champion already in `fearless_locked`, `blue_bans`, `red_bans`, `blue_picks`, or `red_picks`.
- `fearless_tax` must stay strictly bounded (`0.0 <= fearless_tax <= 1.0`, displayed as `0–100` in the UI).
- Extreme BO5 Game 5 states (40 champions globally locked, multiple players depleted to `0` remaining high-mastery champions) must never raise HTTP 500 or division-by-zero errors across `/api/draft/evaluate`, `/api/draft/recommend`, and `/api/brief/export`.

## 5. Mandatory Verification & Workflow Logging
- After any backend change, add or update corresponding tests in `backend/tests/test_api.py` and run the full `pytest` suite using the project virtual environment (`.venv/Scripts/python.exe -m pytest backend/tests -v` or `backend/.venv` if configured).
- After tests pass, append a concise entry documenting the session, changes, and verification result to `WORKFLOW_LOG.md`.
