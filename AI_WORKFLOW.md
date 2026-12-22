# FearlessOps — AI-Powered Engineering Workflow Story

> **TL;DR:** How we combined repository-level guardrails (`.junie/guidelines.md`), **PyCharm + JetBrains Agent Sessions**, static quality checks (`ruff` / `mypy` / `bandit`), and human review gates to build FearlessOps — backed by **728 official GRID pro series (1,697 games)**, a **3-tier leak-free chronological ML win model**, and **72/72 passing backend tests** (`19` integration + `53` parametrized invariant cases across `37` invariant test functions).

---

## 1. Workflow Architecture & Agent Division of Labor

Instead of treating AI as an unbounded code generator, we separated responsibilities by **blast radius** and anchored every session with shared repository contracts:

| Layer | Tool / Agent | Responsibility | Verification Gate |
| :--- | :--- | :--- | :--- |
| **Shared Guardrails** | `.junie/guidelines.md` + `.idea/runConfigurations/Pytest_Backend.xml` | Enforce 100% English esports terminology, static JSON immutability, Game 5 (40-lock) invariants, and single-port 1 GB RAM deployment rules | Checked automatically at session start |
| **Core Feature Engineering (IDE-Native)** | **PyCharm 2026.3.1 + Junie / JetBrains Agent Sessions** | Scoped, high-precision backend features requiring schema alignment, coach-facing domain copy, and regression tests (`Series Fearless Lock Timeline` in v1; **`Player Checkmate Pinch & Next-Game Cliff`** in v2.5) | In-IDE Diff review + `Pytest Backend` run configuration |
| **Pipeline, ML, UI & QA Automation** | **Antigravity (CLI/Workbench Agent)** | Streaming GRID ingestion (`728 series / 1,697 games`), chronological time-split ML training (`win_model.py`), single-screen React UI, dual-viewport verification (`1440×900` & `1920×1080`), static scan loop, and invariant test expansion | `ruff` + `mypy` + `bandit` + `pytest` + `tsc && vite build` |
| **Human Coach & Engineering Review** | **Developer (Human-in-the-Loop)** | Architectural framing, statistical sanity checks (preventing leakage & grade inflation), UX pacing on live BO5 Game 5 scenarios, and final commit/push decisions | Manual stage-craft audit + live GCP smoke test |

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
- **Test Verification**: 3/3 targeted regressions passed; suite expanded from **15 → 18 passed (0.69s)**; `git diff --check` clean.

![JetBrains Agent Session Diff and Pytest Green Result](docs/images/jetbrains-air-checkmate-pinch-result.jpg)

---

## 3. Quality Closed-Loop (Static Analysis + Invariant Test Expansion)

We ran a **before → fix non-business-risk items → re-scan → verify with tests** loop across `backend/app` (full raw reports and command log in [`docs/quality/README.md`](./docs/quality/README.md)).

### Scanner Honesty Note (Why Not Qodana Here)
We first installed and invoked the official **JetBrains Qodana CLI (`v2026.3.4`)** directly:
- Docker mode failed because Docker is not installed (`dial unix /var/run/docker.sock: no such file or directory`).
- Native mode (`--within-docker=false`) began downloading `qodana-QDPYC-263.9295.70.tar.gz` at only **21.8 MB (1%) after ~40 seconds**, which would take ~40–60+ minutes in this environment.
- Therefore, the numbers below come from **`ruff 0.17.8`**, **`mypy 2.5.0`**, and **`bandit 1.9.4`**, **not** Qodana.

### Before vs. After Scan Findings (`backend/app`)

| Tool | Before | After | Delta | Scope of Fixes (Zero Business-Logic Changes) |
| :--- | :---: | :---: | :---: | :--- |
| **`ruff check backend/app`** | **11** | **1** | **-10** | Removed unused `Any` & `DraftAction` imports (`F401`), sorted imports (`I001`), prefixed unused `_pd_scaled` (`RUF059`), dropped redundant `int(round(...))` (`RUF046`), merged `startswith(("+", "-"))` (`PIE810`), simplified nested `if` (`SIM102`). Remaining 1 item is `B008` (`Query(default=None)` in `main.py`), kept intentionally as idiomatic FastAPI. |
| **`mypy backend/app`** (`--ignore-missing-imports --no-strict-optional`) | **14** | **0** | **-14** | Added `Literal[...]` annotations in `win_model.py`, `draft_engine.py`, `checkmate_pinch.py`; renamed shadowed variables (`high_mastery_ids` in `checkmate_pinch.py`, `pinch` in `brief.py`). |
| **`bandit -r backend/app`** | **0** | **0** | **0** | 0 Low / 0 Medium / 0 High across 2,373 → 2,396 LOC scanned (`0` lines skipped). |

### Test Suite Expansion (`18 → 71 passed`)
Added [`backend/tests/test_invariants.py`](./backend/tests/test_invariants.py) (`37` test functions, expanding to `53` parametrized cases) alongside the existing `18` tests in [`backend/tests/test_api.py`](./backend/tests/test_api.py):
- **`win_model`**: `_sigmoid` clamping/symmetry/monotonicity, `[0.20, 0.80]` output bounds under extreme inputs, 3σ winsorization invariance, meta-WR & Elo monotonicity, Pure Draft Elo-invariance, CI ordering & bounds, attribution sign consistency, damage-balance comp signals.
- **`checkmate_pinch`**: `0/1/2/3` remaining comfort severity thresholds, inclusive `0.75` mastery boundary, filled single-role vs. flex-role handling, weighted WR-drop math & non-negativity, all 5 recommendation branches, Game 1–4 cliff emission and Game 5 / 40-lock suppression.
- **`draft_engine`**: 20-step sequence invariants, Fearless Lock deduplication & future-game filtering, unknown team/champion/order/overflow `DraftValidationError` checks, Game 1 empty state, composition warning thresholds, and `S/A/B/C` verdict rubric boundaries.
- **`brief` export**: Game 1 & completed 20-step briefs, summary-vs-state consistency, balanced Markdown table columns, 100% English output.
- **API contracts**: exact `/api/health` schema, `404` missing resources, `422` Pydantic validation errors, `400` business-logic errors across draft endpoints, champion filter/search behavior, `alpha` extreme ordering, and `/api/teams` roster integrity.

Verified with `.venv/bin/pytest backend/tests -v` → **`71 passed, 1 warning in 2.44s`**.

---

## 4. Human Gates & Where AI Failed

AI workflows only become trustworthy when failure modes, platform blocks, and human-in-the-loop gates are recorded honestly:

### Human Gates Enforced
- **No Unreviewed Logic Changes**: Static-analysis cleanups were restricted strictly to unused imports, formatting/style, and type annotations; backend scoring and draft rules were left untouched.
- **Statistical & Domain Sanity**: Every ML change was gated on strict chronological 80/20 series holdout metrics (`1,319` train / `378` holdout games) and manual review of real C9 BO5 Game 5 states.
- **Release & Repo Hygiene**: Raw GRID `.jsonl.zst` files never enter Git; `LICENSE` and production GCP infrastructure remain untouched during automated QA passes; human owns final review, commit, and push.

### Real Failures & Honest Platform Issues
1. **Junie License / Quota Block (Unresolved Platform Issue)**
   - *What happened:* While running JetBrains workflows, **Junie reported a license blocked / out-of-credits error even though the account's AI Ultimate quota was 100% unused**.
   - *Status & workaround:* Suspected platform/licensing bug in the IDE surface. Rather than hiding or fabricating Junie outputs, we logged the block transparently and continued with other agent tools. On 2026-12-23 we installed the standalone **Junie CLI (26.12.2)** and authenticated with a CLI token from the same AI Ultimate account — Junie then ran successfully (see §4.1), so the block appears specific to the earlier IDE session, not the entitlement itself.
2. **Qodana CLI Unavailable in Headless Sandbox (Resolved via Fallback)**
   - *What happened:* Official Qodana CLI `v2026.3.4` could not run without Docker, and native download crawled at 1% (21.8 MB / ~40s).
   - *Resolution:* Documented the exact failure and substituted `ruff` + `mypy` + `bandit` with raw before/after logs committed in `docs/quality/`.
3. **Virtual Environment Path Mismatch (Self-Recovered by Agent)**
   - *What happened:* A prompt referenced `backend\.venv\Scripts\python.exe`, which did not exist after consolidating dependencies at repo root.
   - *Resolution:* The JetBrains agent located the root `.venv\Scripts\python.exe`, ran all 18 tests cleanly, and noted the fallback in its handoff.
4. **Game 5 Bootstrap CI Extrapolation & Verdict Grade Inflation (Caught in Human Review)**
   - *What happened:* On 40-locked BO5 Game 5 states, standardized features extrapolated far outside Games 1–2 norms, widening Bootstrap 95% confidence intervals to `±13.7%` while an initial rubric awarded **`Grade S`** to a **`53.8%`** win probability.
   - *Resolution:* Added `[-3.0, 3.0]` 3σ winsorization in `win_model.py` (converging Game 5 opening CI to `50.5% ±9.8%`), disclosed sparse-sample uncertainty in `Model & Data`, and tightened the verdict rubric (`S >= 57.5%`, or `>= 55.0%` with Checkmate suppression). Now verified automatically by `test_win_model_eval_linear_winsorizes_at_3_sigma` and `test_compute_draft_verdict_grade_rubric`.
5. **1440px MacBook Top-Bar Clipping Risk (Caught Before Release)**
   - *What happened:* The v2.0 top command bar passed `1920×1080` with only 12px to spare (`x = 1908px`), which would clip buttons on `1440px` laptops.
   - *Resolution:* Enforced dual-viewport headless regression checks (`1440×900` and `1920×1080`) verifying single-row 56px navigation (`1428 <= 1440`), zero outer scrollbars, and `235/235` loaded Riot Data Dragon champion assets.

---

### 4.1 Junie CLI Session (2026-12-23): SPA Path-Traversal Fix

After the IDE license block above, we installed **Junie CLI 26.12.2** on our cloud VM, authenticated via a CLI token (`junie.jetbrains.com/cli`) from the same AI Ultimate account, and ran a real non-interactive session against this repository (`--trust-project`). Full sanitized session log: [`docs/junie/session-2026-12-23-spa-traversal.log`](./docs/junie/session-2026-12-23-spa-traversal.log).

- **Task given to Junie:** review `backend/app` for one real, small, low-risk bug; fix only that issue; add a regression test that fails without the fix; run the full backend suite.
- **What Junie found:** the SPA catch-all handler in `backend/app/main.py` joined the request path onto `frontend/dist` without containment checking, so `../` (or a symlink inside `dist`) could serve files outside the frontend build directory.
- **Fix:** resolve the candidate path and reject anything not relative to the resolved `FRONTEND_DIST` with 404 (`backend/app/main.py`), plus `test_spa_files_cannot_escape_frontend_directory` covering traversal, symlink escape, normal asset serving, client-route fallback, and unknown API routes (`backend/tests/test_api.py`). Junie verified the new test failed before the fix and passed after.
- **Result:** backend suite **72 passed** (1 deprecation warning), independently re-run by us after the session. No API shapes, data files, or deployment changed; production GCP untouched.

---

## 5. Quantified Results

- **Real Esports Data Pipeline:** `728` GRID pro series / `1,697` games / `21` teams / `105` players parsed in `23.1s`; raw `.jsonl.zst` excluded from Git; processed bundle + 100-bootstrap ML artifact totals **`0.247 MB`**.
- **Strict Chronological Time-Split Ablation** (`1,319` train / `378` holdout games, zero future leakage):
  - Tier 1 Baseline (Meta WR + Side): `ROC-AUC 0.5131` · `Brier 0.2614` · `Log-Loss 0.7173` · `Accuracy 51.3%`
  - Tier 2 Pure Draft (Mastery + Comp + Fearless Squeeze): `ROC-AUC 0.6048 (+0.0917)` · `Brier 0.2495` · `Log-Loss 0.6962` · `Accuracy 57.7%`
  - Tier 3 Full Pro (+ Leak-Free Rolling Team Elo): `ROC-AUC 0.6386 (+0.1255)` · `Brier 0.2433` · `Log-Loss 0.6877` · `Accuracy 58.7%`
- **Static Quality & Tests:** `ruff 11 → 1` (1 accepted FastAPI `B008`), `mypy 14 → 0`, `bandit 0 → 0`, **`72/72` pytest cases passing**, live deployment at [https://136-69-145-98.sslip.io](https://136-69-145-98.sslip.io).

---

## 6. Constructive Feedback for the JetBrains Agent Team

1. **Clearer Junie License / Credit Diagnostics:** When an account shows 100% unused AI Ultimate quota yet Junie rejects requests as license blocked / out of credits, surfacing the exact entitlement/billing mismatch code (and a one-click refresh) would save hours of debugging.
2. **Session-Scoped Diff Counter vs. Unpushed Branch Diff:** In PyCharm's `Review Code` header, when a repository has local commits not yet pushed to `origin/main`, the diff badge aggregates all unpushed branch lines (e.g., `+1697 -0`) rather than isolating the current agent session's `+267 -1`. Adding a toggle for *Current Session Only* would make multi-commit review sharper.
3. **Model Tier Defaults for Multi-File Backend Tasks:** `New Session` defaulted to `Lite`, which is great for quick edits but underpowered for multi-file schema + service + regression-test tasks. A subtle hint when a prompt spans 3+ files would prevent wasted first attempts.
