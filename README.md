# FearlessOps — BO5 Fearless Draft & Macro Scouting Workbench

> **Live Demo (Zero-Setup, HTTPS):** **[https://136-69-145-98.sslip.io](https://136-69-145-98.sslip.io)**
> **Cloud9 × JetBrains Hackathon (Track 2: LoL Macro Scouting & Draft Management)**
> Zero-spreadsheet League of Legends 0–15 minute macro scouting + BO5 Fearless Draft decision sandbox with Pool Depletion Radar and Dual-Axis AI Recommendations.

### Built with JetBrains PyCharm + Junie
FearlessOps was engineered and verified using **JetBrains PyCharm 2026.3.1 + Junie**. In addition to end-to-end backend/frontend testing, Junie autonomously implemented the coach-facing **`## Series Fearless Lock Timeline`** Markdown table in `backend/app/services/brief.py`, added regression tests in `backend/tests/test_api.py` (`10 passed`), and recorded the session in [`WORKFLOW_LOG.md`](./WORKFLOW_LOG.md).

---

## Key Capabilities

- **Instant Demo (Zero-Setup)**: Auto-loads `Cloud9 vs. FlyQuest (BO5 Game 3)` with 20 Fearless-locked champions, live 0–15m scouting cards, calibrated `CRITICAL / WATCHLIST / HEALTHY` pool alerts, and Top-5 draft recommendations—no login or API key required.
- **0–15m Opponent Macro Scouting**: `Avg GD@15`, `First Blood %`, `Voidgrub Priority`, `1st Dragon %`, `Lane Resource Tilt` chart, and 3 data-backed Anti-Strat Insights.
- **20-Step Pro Fearless Draft State Machine**: Standard `Ban1[6] -> Pick1[6] -> Ban2[4] -> Pick2[4]`, global lock enforcement (`10 * (k - 1)`), Undo, Swap Sides, Game 1–5 stepper, and `Complete Game -> Advance to Next Game`.
- **3-Tier Champion Pool Depletion Radar**:
  - `CRITICAL`: `<= 1` remaining high-mastery (`>= 0.75`) champion
  - `WATCHLIST`: `2` remaining high-mastery champions
  - `HEALTHY`: `>= 3` remaining high-mastery champions
- **Dual-Axis AI Recommender**: Blends `Current Win Delta` (scikit-learn LogisticRegression) with cross-game `Fearless Tax` via a live `Strategy Weight Slider` (`alpha`), with 2–3 human-readable tactical tags per recommendation.
- **Model & Data Transparency + GRID Telemetry Adapter**: Inspect normalized ML feature weights, Fearless Tax math, and ingest live GRID-formatted match JSON via `POST /api/data/import-match`.
- **One-Click Tactical Brief Export**: Coach-ready Markdown brief with Copy, `.md` Download, and Print / Save PDF.

---

## Architecture

```text
+-------------------------------------------------------------------+
|                   FearlessOps Single-Service App                  |
|                                                                   |
|  [ React 18 + TS + Tailwind + Recharts ]  <--- Static SPA (/)     |
|                      |                                            |
|                      v  REST JSON (/api/*)                        |
|  [ FastAPI Backend (uvicorn :8000) ]                              |
|    ├── Draft Engine        (20-step BO5 state machine + 3-tier)   |
|    ├── Dual-Axis Engine    (WinDeltaModel + Fearless Tax)         |
|    ├── Scouting & GRID     (0-15m macro + live JSON import)       |
|    └── Tactical Brief      (Markdown / PDF brief generator)       |
|                      |                                            |
|                      v                                            |
|  [ Processed Data Store ]  <--- Riot Data Dragon (Patch 16.24.1)  |
|                            <--- Oracle's Elixir CSV (optional)    |
+-------------------------------------------------------------------+
```

---

## Quick Local Start

### Option A: Single-Service Production Mode (Port 8000)
```bash
# 1. Install backend dependencies & build data
python -m venv .venv
.venv/Scripts/pip install -r backend/requirements.txt
.venv/Scripts/python backend/scripts/fetch_ddragon.py
.venv/Scripts/python backend/scripts/build_dataset.py

# 2. Build frontend production bundle (auto-served by FastAPI)
cd frontend && npm install && npm run build && cd ..

# 3. Start single FastAPI server (serves UI + API at http://127.0.0.1:8000)
cd backend && ../.venv/Scripts/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Option B: Dev Mode with Hot Reload (Ports 8000 + 5173)
```bash
# Terminal 1 (Backend)
cd backend && ../.venv/Scripts/uvicorn app.main:app --reload --port 8000

# Terminal 2 (Frontend with /api proxy)
cd frontend && npm run dev
```

---

## Switching to Live Oracle's Elixir CSV Data

Place any Oracle's Elixir match CSV file(s) into `data/raw/` and rebuild the processed dataset:

```bash
python backend/scripts/build_dataset.py
```

The pipeline automatically detects `data/raw/*.csv`, aggregates 0–15 minute team metrics (`golddiffat15`, `firstblood`, `void_grubs`, `dragons`), and updates the `Model & Data` transparency badge to `Oracle's Elixir Live CSV`.

---

## Docker Deployment (Single Container)

```bash
docker build -t fearless-ops .
docker run -p 8000:8000 -e PORT=8000 fearless-ops
```

Also includes `render.yaml` for one-click deployment to Render Web Services.
