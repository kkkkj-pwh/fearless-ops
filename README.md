# FearlessOps v2.5 — BO5 Fearless Draft & Macro Scouting Workbench

> **Live Demo (Zero-Setup, HTTPS):** **[https://136-69-145-98.sslip.io](https://136-69-145-98.sslip.io)**  
> **Cloud9 × JetBrains Hackathon (Track 2: LoL Macro Scouting & Draft Management)**  
> Zero-spreadsheet League of Legends 0–15 minute macro scouting + BO5 Fearless Draft decision sandbox powered by **official GRID pro match data (728 Series · 1,697 Games · 21 Teams · 105 Players)**, a **3-tier leak-free chronological ML model**, **Opponent Ghost Sparring AI**, and **Player Checkmate Pinch** detection.

### Judge Path (60 Seconds)
1. **Open Live Demo:** Visit **[https://136-69-145-98.sslip.io](https://136-69-145-98.sslip.io)** (zero login, single-port HTTPS, cold-start ready).
2. **Click `Instant Demo`:** Loads **`FlyQuest vs. Cloud9 Kia · BO5 Game 5 (40 Fearless Locks)`** (`grid-2953533-g5`) with pre-populated bans and live recommendations (or switch between 5 real C9 Game 3–5 scenarios).
3. **What to Look At:**
   - **Win Prob ± 95% CI + Live 0–15m Map Script:** Watch Lane Prio, Voidgrub/Dragon edges, and the Jungle Call update on every pick/ban.
   - **Player Checkmate Pinch:** Inspect opponent roles squeezed to `<= 1` (`CHECKMATE`) or `2` (`PINCH READY`) remaining comfort picks, plus `NEXT-GAME CLIFF` warnings in Games 1–4.
   - **Opponent Ghost AI & `Audit Pro Pick`:** Step against the GRID-grounded Ghost AI, or compare FearlessOps's Top-1 recommendation against the historical pro pick and actual WIN/LOSS outcome.
   - **`Auto-Finish` → Verdict & Brief Export:** Complete all 20 steps to view the `S/A/B/C` Post-Draft Verdict and export a coach-ready Markdown brief.

### 3-Tier Chronological Holdout Ablation (Leak-Free)
Chronological 80/20 series split: **1,319 train games (582 series)** → **378 future holdout games (146 series)** (zero future leakage; Rolling Team Elo is snapshotted strictly before each series):

| Tier / Feature Set | ROC-AUC | Δ AUC | Brier | Log-Loss | Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Tier 1 · Baseline** (Champion Meta WR + Side) | `0.5131` | — | `0.2614` | `0.7173` | `51.3%` |
| **Tier 2 · Pure Draft** (+ Mastery + Comp + Fearless Squeeze) | `0.6048` | `+0.0917` | `0.2495` | `0.6962` | `57.7%` |
| **Tier 3 · Full Pro** (+ Leak-Free Rolling Team Elo) | **`0.6386`** | **`+0.1255`** | **`0.2433`** | **`0.6877`** | **`58.7%`** |

### Quality & Tests
- **Backend Test Suite:** `.venv/bin/pytest backend/tests -v` → **`71 passed`** (`18` end-to-end API tests in `test_api.py` + `53` parametrized invariant cases across `37` functions in `test_invariants.py`, `2.44s`).
- **Static Analysis (`backend/app`):** `ruff 11 → 1` (1 accepted FastAPI `B008`), `mypy 14 → 0`, `bandit 0 → 0` — raw before/after logs & honest Qodana fallback notes in **[`docs/quality/README.md`](./docs/quality/README.md)**.

### Built with JetBrains PyCharm, Air & Documented AI Workflow
FearlessOps was engineered with **JetBrains PyCharm 2026.3.1**, **JetBrains Air**, and documented multi-agent guardrails (see **[`AI_WORKFLOW.md`](./AI_WORKFLOW.md)** for the quality closed-loop, human gates, and honest note on the unresolved Junie license block):
- **[`.junie/guidelines.md`](./.junie/guidelines.md)** — Repository-wide agent engineering rules (1 GB RAM runtime budget, 100% English esports terminology, read-only static JSON, Fearless Draft invariants, mandatory `pytest` verification).
- **[`.idea/runConfigurations/Pytest_Backend.xml`](./.idea/runConfigurations/Pytest_Backend.xml)** — Portable `$PROJECT_DIR$` PyCharm test configuration for one-click backend regression runs.
- **[`WORKFLOW_LOG.md`](./WORKFLOW_LOG.md)** — Chronological log of JetBrains PyCharm, Junie (`## Series Fearless Lock Timeline` table), and JetBrains Air (`Player Checkmate Pinch & Next-Game Cliff` detector) sessions.

---

## Key Capabilities (v2.5)

- **Official Real GRID Pro Corpus (Zero Raw Data in Git)**: Stream-ingested from **728 pro series / 1,697 games** across **21 pro teams (105 players)** including Cloud9 Kia, FlyQuest, Team Liquid, Gen.G, T1, and G2. Raw `.jsonl.zst` files are strictly gitignored; only lightweight aggregated JSONs and a `17.6 KB` model artifact ship to production—cold-starting effortlessly on a **1 GB RAM `e2-micro`** single-port server.
- **Instant Demo (5 Real C9 BO5 Scenarios)**: Auto-loads **`FlyQuest vs. Cloud9 Kia · BO5 Game 5 (40 Fearless Locks)`** (`grid-2953533-g5`) with one-click switching across 5 real Cloud9 BO5 Game 3–5 inflection points (`grid-3000374-g4`, `grid-2825047-g5`, etc.).
- **Opponent Ghost Sparring AI + 30s Stage Clock + Auto-Finish Verdict**:
  - Toggle **`vs. Ghost AI`** or trigger **`Ghost Step`** (`POST /api/draft/ghost-move`) to spar against a data-driven pro opponent AI grounded in real GRID side tendencies, comfort mastery, and pool pressure—complete with a 1-line **Ghost Tactical Rationale** banner and Top-2 alternatives.
  - Enable the optional **`30s Stage Clock`** for live stage pressure, or click **`Auto-Finish`** to watch all 20 steps play out dynamically and open the **`Post-Draft Verdict`** modal (`S / A / B / C` grade, Final Win Prob ± 95% CI, Top-3 Attribution Drivers, and 0–15m Win Condition).
- **Live 0–15m Map Script (`BP ↔ Macro` Coupling)**: Every ban/pick dynamically recomputes **Top / Mid / Bot Lane Prio**, **6:00 Voidgrub vs. 5:30 First Dragon** objective edges, and an actionable **Jungle Call** directly beneath the win probability bar.
- **Player Checkmate Pinch & Next-Game Cliff** *(built with JetBrains Air)*:
  - Highlights opponent players with `<= 1` (`CHECKMATE`) or `2` (`PINCH READY`) remaining comfort champions, projected opponent win-rate drop (`-X.X% WR`), and an executable Phase 2 denial sequence.
  - Emits a compact **`NEXT-GAME CLIFF`** warning strip in Games 1–4 when an enemy role is one pick away from collapsing next game (auto-hidden in Game 5).
- **Audit Actual Pro Pick**: Compares what the pro team historically drafted in the real GRID BO5 game (plus actual WIN/LOSS outcome) side-by-side against FearlessOps's Top-1 recommendation (`Win Prob Delta` + `Fearless Tax Delta`).
- **0–15m Opponent Macro Scouting & Blue/Red Draft Tendencies**: Switch between `0–15m Macro` (GD@15, First Blood %, Voidgrubs, 1st Dragon, Lane Resource Tilt, and Anti-Strat Insights with real `GRID Series #` citations) and `Blue / Red Draft` (side win rates, Top-3 Blue B1 priorities, Top-3 Red first-rotation bans).
- **One-Click Tactical Brief Export**: Exports coach-ready Markdown (Copy, `.md` Download, Print / Save PDF) including `## Blue vs. Red Draft Tendencies`, `## Series Fearless Lock Timeline`, and `## Checkmate Pinch Opportunities`.

---

## 3-Tier Chronological Holdout Ablation (Leak-Free)

Trained on **1,319 earlier games (582 series)** and evaluated on a strict future holdout of **378 later games (146 series)** using `scikit-learn` L2 Logistic Regression. **Rolling Team Elo** is computed strictly sequentially (reading pre-series Elo before updating with series outcomes—zero future leakage). Live inference computes **B=100 Bootstrap 95% Confidence Intervals** (3σ z-winsorized) and exact **Log-Odds Attribution Drivers** in `<1ms`:

| Tier / Feature Set | Holdout ROC-AUC | Δ vs. Baseline | Brier Score | Log-Loss | Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Tier 1 · Baseline** (Champion Meta WR + Side) | `0.5131` | — | `0.2614` | `0.7173` | `51.3%` |
| **Tier 2 · Pure Draft** (+ Mastery + Comp + Fearless Squeeze) | `0.6048` | `+0.0917` | `0.2495` | `0.6962` | `57.7%` |
| **Tier 3 · Full Pro** (+ Leak-Free Rolling Team Elo) | **`0.6386`** | **`+0.1255`** | **`0.2433`** | **`0.6877`** | **`58.7%`** |

---

## Architecture

```text
+-----------------------------------------------------------------------+
|                    FearlessOps v2.5 Single-Service App                |
|                                                                       |
|  [ React 18 + TS + Tailwind + Recharts ]  <---- Static SPA (/)        |
|                      |                                                |
|                      v  REST JSON (/api/*)                            |
|  [ FastAPI Backend (uvicorn :8000, 1 worker, <120 MB RAM) ]           |
|    ├── Draft Engine & Verdict  (20-step BO5 + Live 0-15m Map Script)  |
|    ├── 3-Tier WinDeltaModel    (L2 LR + B=100 95% CI + Log-Odds)      |
|    ├── Ghost Sparring AI       (In-character pro opponent BAN/PICK)   |
|    ├── Checkmate Pinch Engine  (Player strangle + Next-Game Cliff)    |
|    ├── Dual-Axis Recommender   (Win Delta <-> Fearless Tax slider)    |
|    └── Pro Pick Audit & Brief  (GRID Series provenance + Markdown)    |
|                      |                                                |
|                      v                                                |
|  [ Processed Read-Only Store ] <--- Official GRID (728 Series)        |
|                                <--- Riot Data Dragon (Patch 16.24.1)  |
+-----------------------------------------------------------------------+
```

---

## Quick Local Start

### Option A: Single-Service Production Mode (Port 8000)
```bash
# 1. Create venv & install backend dependencies
python -m venv .venv
.venv/Scripts/pip install -r backend/requirements-prod.txt

# 2. Build frontend production bundle (auto-served by FastAPI)
cd frontend && npm install && npm run build && cd ..

# 3. Start single FastAPI server (serves UI + API at http://127.0.0.1:8000)
cd backend && ../.venv/Scripts/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Option B: Run Full Regression Test Suite (`71 passed`)
```bash
.venv/bin/pytest backend/tests -v
```
*(On Windows: `.venv\Scripts\python.exe -m pytest backend/tests -v` — 18 API integration tests in `backend/tests/test_api.py` + 53 parametrized invariant cases across 37 functions in `backend/tests/test_invariants.py`.)*

### Option C: Dev Mode with Hot Reload (Ports 8000 + 5173)
```bash
# Terminal 1 (Backend)
cd backend && ../.venv/Scripts/uvicorn app.main:app --reload --port 8000

# Terminal 2 (Frontend with /api proxy)
cd frontend && npm run dev
```

---

## Production Deployment (1 GB RAM `e2-micro` & Docker)

- **Lightweight GCP `e2-micro` Bundle**: Run `deploy/package_release.ps1` locally to bundle `backend/app/`, `backend/data/processed/`, `backend/requirements-prod.txt`, `frontend/dist/`, and `deploy/setup_server.sh` into `deploy/fearlessops-release.tar.gz` (zero build on server, automatic 2 GB swap + systemd + Caddy HTTPS).
- **Single-Container Docker / Render**:
  ```bash
  docker build -t fearless-ops .
  docker run -p 8000:8000 -e PORT=8000 fearless-ops
  ```
  Also includes `render.yaml` for one-click deployment to Render Web Services.


## Custom AI Workflow & Data Tool Builds

FearlessOps itself is a local statistics / ML model — the analysis above runs on local statistical and ML modeling, not on a hosted LLM. Separately, I take on small custom builds: LLM API workflow chaining, data cleaning and automation scripts, and lightweight web data tools built to spec.

Contact: kkkjk31@gmail.com
