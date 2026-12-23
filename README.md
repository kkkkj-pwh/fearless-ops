# FearlessOps v2.5 — BO5 Fearless Draft & Macro Scouting Workbench

> **"It's 2-2. Forty champions are locked. FlyQuest first-picked Kalista. What should C9 be ready to play if FlyQuest attacks its last comfort pick instead?"**

- **Live Demo (Zero-Setup, HTTPS):** **[https://136-69-145-98.sslip.io](https://136-69-145-98.sslip.io)** — Cloud9 × JetBrains Hackathon (Track 2: LoL Macro Scouting & Draft Management)
- **60-Second Judge Path:** **Game 5 loads automatically → Audit → expand a C9 CHECKMATE row → Ghost Step → check Map Script**

FearlessOps turns **official GRID pro match data (728 Series · 1,697 Games · 21 Teams · 105 Players)** into a zero-spreadsheet BO5 Fearless Draft decision sandbox and 0–15m macro scouting workbench—with a **3-tier leak-free chronological ML model**, **Opponent Ghost Sparring AI**, **Player Checkmate Pinch** detection, and one-click tactical brief export.

### Quick Verification & Tool Attribution
- **Tests (reproducible):** `cd backend && python -m pytest tests -q` → **`72 backend pytest cases: 19 API/integration + 53 invariant cases; one warning`** (earlier checkpoint before the Junie CLI SPA path-traversal test was `71`: `18` API + `53` invariant cases).
- **Static Analysis (`backend/app`):** `ruff 11 → 1` (1 accepted FastAPI `B008`), `mypy 14 → 0`, `bandit 0 → 0` — raw logs and Qodana fallback notes in **[`docs/quality/README.md`](./docs/quality/README.md)**.
- **Contributors & Honest Tool Attribution** *(Devpost declarations: **Junie: "Yes extensively"** · **JetBrains Air: "No"**)*:
  - **Gemini / Antigravity (`agy`)** — primary development (GRID pipeline, ML model, backend/frontend features, static-scan loop, invariant test expansion).
  - **Junie CLI (`26.12.2`)** — security/bug audit & fix: real session fixing SPA path traversal + regression test in **[`docs/junie/session-2026-12-23-spa-traversal.log`](./docs/junie/session-2026-12-23-spa-traversal.log)** (`72 passed`).
  - **PyCharm Agent Sessions** — isolated IDE feature session for `Player Checkmate Pinch & Next-Game Cliff` (commit `c73ddac`). *Historical mislabel note: commit `c73ddac` (`feat(air)`), screenshot filenames `docs/images/jetbrains-air-*.jpg`, and an earlier `WORKFLOW_LOG.md` row mislabeled PyCharm Agent Sessions as "JetBrains Air". JetBrains Air was **not** used.*
  - **Developer (human)** — architectural decisions, statistical/domain sanity checks, Devpost disclosures, and final acceptance.
- **Guardrails & Logs:** **[`.junie/guidelines.md`](./.junie/guidelines.md)** · **[`.idea/runConfigurations/Pytest_Backend.xml`](./.idea/runConfigurations/Pytest_Backend.xml)** · **[`AI_WORKFLOW.md`](./AI_WORKFLOW.md)** · **[`WORKFLOW_LOG.md`](./WORKFLOW_LOG.md)**

---

## Key Capabilities (v2.5)

- **Official Real GRID Pro Corpus (Zero Raw Data in Git)**: Stream-ingested from **728 pro series / 1,697 games** across **21 pro teams (105 players)** including Cloud9 Kia, FlyQuest, Team Liquid, Gen.G, T1, and G2. Raw `.jsonl.zst` files are strictly gitignored; only lightweight aggregated JSONs and a `17.6 KB` model artifact ship to production—cold-starting effortlessly on a **1 GB RAM `e2-micro`** single-port server.
- **Instant Demo (5 Real C9 BO5 Scenarios)**: Auto-loads **`FlyQuest vs. Cloud9 Kia · BO5 Game 5 (40 Fearless Locks)`** (`grid-2953533-g5`) with one-click switching across 5 real Cloud9 BO5 Game 3–5 inflection points (`grid-3000374-g4`, `grid-2825047-g5`, etc.).
- **Opponent Ghost Sparring AI + 30s Stage Clock + Auto-Finish Verdict**:
  - Toggle **`vs. Ghost AI`** or trigger **`Ghost Step`** (`POST /api/draft/ghost-move`) to spar against a data-driven pro opponent AI grounded in real GRID side tendencies, comfort mastery, and pool pressure—complete with a 1-line **Ghost Tactical Rationale** banner and Top-2 alternatives.
  - Enable the optional **`30s Stage Clock`** for live stage pressure, or click **`Auto-Finish`** to watch all 20 steps play out dynamically and open the **`Post-Draft Verdict`** modal (`S / A / B / C` grade, Final Win Prob ± 95% CI, Top-3 Attribution Drivers, and 0–15m Win Condition).
- **Live 0–15m Map Script (`BP ↔ Macro` Coupling)**: Every ban/pick dynamically recomputes **Top / Mid / Bot Lane Prio**, **6:00 Voidgrub vs. 5:30 First Dragon** objective edges, and an actionable **Jungle Call** directly beneath the win probability bar.
- **Player Checkmate Pinch & Next-Game Cliff** *(built in PyCharm Agent Sessions; commit `c73ddac` historically mislabeled `feat(air)`)*:
  - Highlights players with `<= 1` (`CHECKMATE`) or `2` (`PINCH READY`) remaining high-mastery comfort champions, historical win-rate drop estimate (`-X.X% WR`), and an executable Phase 2 denial sequence.
  - Emits a compact **`NEXT-GAME CLIFF`** warning strip in Games 1–4 when a role is one pick away from collapsing next game (auto-hidden in Game 5).
- **Audit Actual Pro Pick**: Compares what the pro team historically drafted in the real GRID BO5 game (plus actual WIN/LOSS outcome) side-by-side against FearlessOps's Top-1 recommendation (`Win Prob Delta` + `Fearless Tax Delta`).
- **0–15m Opponent Macro Scouting & Blue/Red Draft Tendencies**: Switch between `0–15m Macro` (GD@15, First Blood %, Voidgrubs, 1st Dragon, Lane Resource Tilt, and Anti-Strat Insights with real `GRID Series #` citations) and `Blue / Red Draft` (side win rates, Top-3 Blue B1 priorities, Top-3 Red first-rotation bans).
- **One-Click Tactical Brief Export**: Exports coach-ready Markdown (Copy, `.md` Download, Print / Save PDF) including `## Blue vs. Red Draft Tendencies`, `## Series Fearless Lock Timeline`, and `## Checkmate Pinch Opportunities`.

> **Known Limitation — Coach Perspective (Default Scenario):** The default Instant Demo scenario (`grid-2953533-g5`) places **FlyQuest (`FLY`) on Blue** and **Cloud9 Kia (`C9`) on Red**. When viewing this scenario as C9's coach, **`CHECKMATE` / `PINCH READY` badges evaluate `red_players` and therefore indicate threats *against* C9 (Red-side vulnerability)**, while the exported tactical brief's opponent-analysis section (`opponent_scout = red_scout or blue_scout`) reads from the **Blue-side perspective** (treating C9 as the opponent). This is a documented limitation of the current demo wiring and is not auto-flipped yet.

---

## Model & 3-Tier Chronological Holdout Ablation (Leak-Free)

FearlessOps separates two things that should not be conflated:

1. **Full-Draft Historical Replay Benchmark (below):** Trained with `scikit-learn` L2 Logistic Regression on **1,319 earlier games (582 series)** and evaluated on **378 later holdout games (146 series)** with zero future leakage (**Rolling Team Elo** is snapshotted strictly before each series). The `0.5131 → 0.6048 → 0.6386` ROC-AUC progression measures **completed-draft win prediction on historical matches**.
2. **Live Draft Recommendation Score (mid-draft sandbox):** Dual-axis heuristic ranking combining a candidate champion's **`current_win_delta`** with **`fearless_tax`** during an incomplete draft. It is **not** evaluated as a standalone holdout ROC-AUC benchmark.

| Tier / Feature Set | Holdout ROC-AUC | Δ vs. Baseline | Brier Score | Log-Loss | Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Tier 1 · Baseline** (Champion Meta WR + Side) | `0.5131` | — | `0.2614` | `0.7173` | `51.3%` |
| **Tier 2 · Pure Draft** (+ Mastery + Comp + Fearless Squeeze) | `0.6048` | `+0.0917` | `0.2495` | `0.6962` | `57.7%` |
| **Tier 3 · Full Pro** (+ Leak-Free Rolling Team Elo) | **`0.6386`** | **`+0.1255`** | **`0.2433`** | **`0.6877`** | **`58.7%`** |

### Methodological Notes (Honest Scope)
- **Bootstrap 95% CI:** The `B=100` bootstrap ensemble resamples **training games** (with replacement, using the fixed training scaler) to reflect coefficient sampling variability in live win-probability intervals (3σ z-winsorized, `<1ms` inference). It is **not** a confidence interval on the holdout ROC-AUC.
- **CHECKMATE & Pinch `%`:** `CHECKMATE` simply counts how many high-mastery comfort champions (`mastery_score >= 0.75`) remain available to a player (`<= 1`; `PINCH READY` is `2`). The reported pinch percentage (`projected_opponent_wr_drop`) is the **historical weighted win-rate difference** between the player's comfort pool and fallback pool (clamped to `>= 0.0%`), **not** a causal penalty estimate.
- **Candidate Champion Delta (`current_win_delta`):** Candidate pick/ban deltas are scored with the **Pure Draft** model **excluding Rolling Team Elo** (`include_elo=False`), isolating draft-specific swings from team-strength priors.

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

### Option B: Run Full Regression Test Suite (`72` cases)
```bash
cd backend && python -m pytest tests -q
```
*(Or from repo root: `.venv/bin/pytest backend/tests -v` · Windows: `.venv\Scripts\python.exe -m pytest backend/tests -v` — **72 backend pytest cases: 19 API/integration + 53 invariant cases; one warning**. Earlier checkpoint before the Junie CLI SPA traversal regression test was `71`: `18` API + `53` invariant cases.)*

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
