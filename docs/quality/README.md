# Backend Static Quality Scan Report (`backend/app`)

> **Important Disclosure — NOT Qodana:** The reports in `before/` and `after/` were generated with **`ruff`**, **`mypy`**, and **`bandit`**, **not** JetBrains Qodana. We genuinely attempted to install and run the official Qodana CLI first, and fell back to equivalent Python static analyzers only after Qodana could not complete in this container environment (exact errors below).

---

## 1. Qodana CLI Attempt & Failure Reason

We downloaded the official Linux `x86_64` Qodana CLI binary (`v2026.3.4`) from `https://github.com/JetBrains/qodana-cli/releases/download/v2026.3.4/qodana_linux_x86_64.tar.gz` into a temporary scratch directory (outside the repo) and verified `qodana version 2026.3.4`.

1. **Docker mode** (`qodana scan --project-dir . --linter jetbrains/qodana-python-community:latest ...`):
   - `docker` is not installed in this environment (`docker: command not found`).
   - Exact Qodana error:
     ```text
     !  Linter jetbrains/qodana-python-community:latest has image value, please use --image param
     ✗  An error occured while connecting to Docker: failed to initialize Docker API:
        failed to connect to the docker API at unix:///var/run/docker.sock;
        check if the path is correct and if the daemon is running:
        dial unix /var/run/docker.sock: connect: no such file or directory
     ```
2. **Native (non-Docker) mode** (`qodana scan --within-docker=false --linter qodana-python-community ...`):
   - Qodana began downloading the standalone linter bundle `qodana-QDPYC-263.9295.70.tar.gz`.
   - After ~40 seconds it had downloaded only **21.8 MB (1%)** (~0.5 MB/s), indicating a multi-GB download that would take ~40–60+ minutes to finish in this sandbox. We canceled the download and ran equivalent local Python static scanners instead.

---

## 2. Equivalent Tools & Exact Commands

Installed into the repo-local `.venv` (Python `3.12.3`, gitignored):
- **`ruff` `0.17.8`** (linting / import hygiene / style / unused variables)
- **`mypy` `2.5.0`** (static type checking, loose config matching existing codebase)
- **`bandit` `1.9.4`** (security static analysis)

Exact commands (identical for `before/` and `after/`):

```bash
.venv/bin/ruff check backend/app --output-format=full > docs/quality/<stage>/ruff.txt 2>&1 || true
.venv/bin/mypy backend/app --ignore-missing-imports --no-strict-optional > docs/quality/<stage>/mypy.txt 2>&1 || true
.venv/bin/bandit -r backend/app -f txt > docs/quality/<stage>/bandit.txt 2>&1 || true
.venv/bin/bandit -r backend/app -f json -o docs/quality/<stage>/bandit.json >/dev/null 2>&1 || true
```

---

## 3. Before vs. After Findings Summary

| Tool | Before | After | Delta | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **`ruff check backend/app`** | **11** | **1** | **-10** | Only `B008` (`Query(default=None)` in `main.py:158`) remains — intentional FastAPI idiom |
| **`mypy backend/app`** (loose) | **14** (in 4 files) | **0** | **-14** | `Success: no issues found in 12 source files` |
| **`bandit -r backend/app`** | **0** (0L/0M/0H) | **0** (0L/0M/0H) | **0** | 2,373 → 2,396 LOC scanned, 0 issues, 0 skipped |

Raw outputs are committed under [`before/`](./before/) and [`after/`](./after/).

---

## 4. Non-Business-Risk Fixes Applied

Zero backend business logic was altered; every edit was limited to unused imports, import sorting, style cleanup, or static type annotations/variable-name shadowing:

- [`backend/app/main.py`](../../backend/app/main.py): Sorted/wrapped import block (`I001`). Intentionally kept `Query(default=None)` (`B008`) as idiomatic FastAPI.
- [`backend/app/models/win_model.py`](../../backend/app/models/win_model.py): Prefixed unused unpacked variable `pd_scaled` → `_pd_scaled` (`RUF059`); annotated `fav_side: Literal["blue", "red"]` (`mypy`).
- [`backend/app/services/data_store.py`](../../backend/app/services/data_store.py): Removed redundant `int(...)` around `round(...)` (`RUF046`).
- [`backend/app/services/draft_engine.py`](../../backend/app/services/draft_engine.py): Removed unused imports `Any` and `DraftAction` (`F401`); sorted imports (`I001`); removed redundant `int(...)` around `round(...)` (`RUF046`); added `Literal[...]` annotations for `alert_level`, `severity`, `lane_defs`, `fav`, and `grade` (`mypy`).
- [`backend/app/services/checkmate_pinch.py`](../../backend/app/services/checkmate_pinch.py): Added `Literal["CHECKMATE", "PINCH_READY", "SAFE"]` annotation for `severity` and renamed `high_mastery` set in the next-game cliff loop to `high_mastery_ids` to avoid shadowing the earlier `list[PlayerChampionEntry]` (`mypy`).
- [`backend/app/services/brief.py`](../../backend/app/services/brief.py): Renamed second loop variable `alert` → `pinch` so `mypy` does not conflate `CheckmatePinchOpportunity` with `PoolDepletionAlert`.
- [`backend/app/services/ghost_sparring.py`](../../backend/app/services/ghost_sparring.py): Merged `startswith("+") or startswith("-")` into `startswith(("+", "-"))` (`PIE810`); removed redundant `int(...)` around `round(...)` (`RUF046`).
- [`backend/app/services/recommender.py`](../../backend/app/services/recommender.py): Combined nested `if` checks into a single conditional (`SIM102`).

---

## 5. Regression Verification

### Earlier Checkpoint (immediately after static-analysis sweep)
```bash
.venv/bin/pytest backend/tests -v
# 71 passed, 1 warning in 2.44s
# (18 API/integration tests in test_api.py + 53 parametrized invariant cases across 36 functions in test_invariants.py)
```

### Current Suite (after Junie CLI SPA path-traversal regression test)
- **72 backend pytest cases: 19 API/integration + 53 invariant cases; one warning** (`test_api.py` grew from `18` → `19` with `test_spa_files_cannot_escape_frontend_directory`).
- Reproducible command:
```bash
cd backend && python -m pytest tests -q
# Or from repo root: .venv/bin/pytest backend/tests -v
```

---

## 6. GitHub Actions Qodana Path (First Run Completed)

Local Qodana did not complete in this sandbox because Docker is unavailable and the standalone native bundle download stalled (see Section 1 above; existing `ruff`/`mypy`/`bandit` records remain unchanged).

To provide a reproducible **real JetBrains Qodana** path without requiring local Docker, we added:
- **Workflow:** [`.github/workflows/qodana.yml`](../../.github/workflows/qodana.yml) — runs `JetBrains/qodana-action@v2026.3` with `pr-mode: false` and `--source-directory=backend`.
  - **Triggers:** `workflow_dispatch` (manual run) and `push` to the `qodana-check` branch **only**. It intentionally does **not** run automatically on pushes to `main`.
  - **`QODANA_TOKEN`:** optional for `qodana-python-community`; required only if uploading reports to Qodana Cloud.
- **Configuration:** [`qodana.yaml`](../../qodana.yaml) — uses `linter: qodana-python-community`, `profile: qodana.recommended`, `bootstrap: pip install -r backend/requirements.txt`, and excludes non-backend paths (`frontend`, `deploy`, `docs`, `backend/data`, `backend/tests`, etc.).

**First Run Status:** **Completed successfully on 2026-12-24** — [Qodana run #1](https://github.com/kkkkj-pwh/fearless-ops/actions/runs/51375731381) (manually triggered on `main`, `qodana-python-community`, backend source). The workflow concluded `success`; detailed findings, if any, are in the run artifacts/checks on GitHub.

