# FearlessOps — AI-Powered Engineering Workflow Story

> **TL;DR:** How we combined repository-level guardrails (`.junie/guidelines.md`), **PyCharm + Junie / JetBrains Agent Sessions**, and multi-agent task orchestration to upgrade FearlessOps from a static prototype into a **real-data BO5 Fearless Draft workbench** backed by **728 official GRID pro series (1,697 games)**, a **3-tier time-split ML win model**, and **18/18 passing backend tests** inside a **0.247 MB** production bundle.

---

## 1. Workflow Architecture & Agent Division of Labor

Instead of treating AI as an unbounded code generator, we separated responsibilities by **blast radius** and anchored every session with shared repository contracts:

| Layer | Tool / Agent | Responsibility | Verification Gate |
| :--- | :--- | :--- | :--- |
| **Shared Guardrails** | `.junie/guidelines.md` + `.idea/runConfigurations/Pytest_Backend.xml` | Enforce 100% English esports terminology, static JSON immutability, Game 5 (40-lock) invariants, and single-port 1 GB RAM deployment rules | Checked automatically at session start |
| **Core Feature Engineering (IDE-Native)** | **PyCharm 2026.3.1 + Junie / Agent Sessions** | Scoped, high-precision backend features requiring schema alignment, coach-facing domain copy, and regression tests (`Series Fearless Lock Timeline` in v1; **`Player Checkmate Pinch & Next-Game Cliff`** in v2.5) | In-IDE Diff review + `Pytest Backend` run configuration |
| **Pipeline, ML & UI Integration** | **Antigravity (CLI/Workbench Agent)** | Streaming GRID ingestion (`728 series / 1,697 games`), chronological time-split ML training (`win_model.py`), single-screen React UI, and headless dual-viewport verification (`1440×900` & `1920×1080`) | `pytest` + `tsc && vite build` + headless Playwright audit |
| **Human Coach & Engineering Review** | **Developer (Human-in-the-Loop)** | Architectural framing, statistical sanity checks (preventing leakage & grade inflation), UX pacing on live BO5 Game 5 scenarios, and final commit isolation | Manual stage-craft audit + live GCP smoke test |

---

## 2. Spotlight Case Study: Building *Checkmate Pinch & Next-Game Cliff* in JetBrains Agent Sessions

To keep our IDE agent contribution cleanly auditable for judges, we locked our v2.5 baseline (`1638d2d`) and delegated the entire **Player Checkmate Pinch & Next-Game Cliff** backend subsystem in a single isolated session—resulting in standalone commit **[`c73ddac`](https://github.com/kkkkj-pwh/fearless-ops/commit/c73ddac)**.

### Task Brief Given to the Agent
- Inspect `main.py`, `draft_engine.py`, `brief.py`, and `teams_scouting.json` under `.junie/guidelines.md`.
- Build `backend/app/services/checkmate_pinch.py` to detect opponent players left with `<=1` (`CHECKMATE`) or `2` (`PINCH_READY`) comfort champions, estimate game-weighted GRID win-rate drop, and emit actionable English draft sequences.
- Detect cross-game **Next-Game Cliff** warnings in Games 1–4 while returning an empty list in Game 5.
- Wire alerts into `POST /api/draft/evaluate` and `POST /api/brief/export`, add 3 targeted regression tests, and verify zero disk mutation.

![JetBrains Agent Session Task Setup](docs/images/jetbrains-air-checkmate-pinch-prompt.jpg)

### Verifiable Output (`c73ddac`)
- **6 files changed (`+267 / -1`)**: `checkmate_pinch.py` (+128), `test_api.py` (+97), `brief.py` (+15), `schemas.py` (+14), `draft_engine.py` (+12 / -1), `WORKFLOW_LOG.md` (+1).
- **Test Verification**: 3/3 targeted regressions passed; full suite expanded from **15 → 18 passed (0.69s)**; `git diff --check` clean.

![JetBrains Agent Session Diff and Pytest Green Result](docs/images/jetbrains-air-checkmate-pinch-result.jpg)

---

## 3. Real Failures, Edge Cases & Human-in-the-Loop Fixes

AI workflows only become trustworthy when failure modes are caught and corrected systematically. Three real incidents shaped FearlessOps v2.5:

1. **Virtual Environment Path Mismatch (Self-Recovered by Agent)**
   - *What happened:* Our prompt referenced `backend\.venv\Scripts\python.exe`, which did not exist on the machine after consolidating dependencies.
   - *Resolution:* Rather than halting or guessing global Python, the JetBrains agent inspected the workspace, resolved the root `.venv\Scripts\python.exe`, ran all 18 tests cleanly, and explicitly logged the fallback in its handoff notes.
2. **Game 5 Bootstrap CI Extrapolation & Verdict Grade Inflation (Caught in Human Review)**
   - *What happened:* On 40-locked BO5 Game 5 states, standardized features extrapolated far outside Games 1–2 norms, widening Bootstrap 95% confidence intervals to `±13.7%` while an initial rubric awarded **`Grade S`** to a **`53.8%`** win probability.
   - *Resolution:* We applied `[-3.0, 3.0]` 3σ winsorization in `win_model.py` (converging Game 5 opening CI to `50.5% ±9.8%`), added an honest sparse-sample disclosure in `Model & Data`, and tightened the verdict rubric (`S >= 57.5%` or `>= 55.0%` with Checkmate suppression; `44.4%` now grades honestly as **`Grade C`**).
3. **1440px MacBook Top-Bar Clipping Risk (Caught Before Release)**
   - *What happened:* Our v2.0 top command bar passed `1920×1080` with only 12px to spare (`x = 1908px`), meaning standard 1440px laptop screens would clip the right-most buttons.
   - *Resolution:* We enforced dual-viewport headless regression checks (`1440×900` and `1920×1080`) verifying single-row 56px navigation (`1428 <= 1440`), zero outer scrollbars, and `235/235` loaded Riot Data Dragon champion assets.

---

## 4. Quantified Results

- **Real Esports Data Pipeline:** `728` GRID pro series / `1,697` games / `21` teams / `105` players parsed in `23.1s`; raw `.jsonl.zst` excluded from Git; processed bundle + 100-bootstrap ML artifact totals **`0.247 MB`**.
- **Strict Chronological Time-Split Ablation** (`1,319` train / `378` holdout games, zero future leakage):
  - Tier 1 Baseline (Meta WR + Side): `ROC-AUC 0.5131` · `Brier 0.2614`
  - Tier 2 Pure Draft (Mastery + Comp + Fearless Squeeze): `ROC-AUC 0.6048 (+0.0917)` · `Brier 0.2495`
  - Tier 3 Full Pro (+ Leak-Free Rolling Team Elo): `ROC-AUC 0.6386 (+0.1255)` · `Brier 0.2433`
- **Reliability:** `18/18` automated backend tests (`0.69s`), `0` TypeScript/Vite build errors, live zero-cold-start deployment at [https://136-69-145-98.sslip.io](https://136-69-145-98.sslip.io).

---

## 5. Constructive Feedback for the JetBrains Agent Team

1. **Session-Scoped Diff Counter vs. Unpushed Branch Diff:** In PyCharm's `Review Code` header, when a repository has local commits not yet pushed to `origin/main`, the diff badge aggregates all unpushed branch lines (e.g., `+1697 -0`) rather than isolating the current agent session's `+267 -1`. Adding a toggle for *Current Session Only* would make multi-commit review much sharper.
2. **Model Tier Defaults for Multi-File Backend Tasks:** `New Session` defaulted to `Lite`, which is great for quick edits but underpowered for multi-file schema + service + regression-test tasks. A subtle hint or auto-recommendation when a prompt spans 3+ files would prevent wasted first attempts.
