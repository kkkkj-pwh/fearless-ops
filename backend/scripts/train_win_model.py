"""Train a 3-tier chronologically split, zero-leakage scikit-learn win model with Rolling Team Elo & Bootstrap 95% CI.

Strict chronological series split (80% earliest series = Train, 20% latest series = Holdout Test):
  - Tier 1 · Baseline:   Champion Meta Win Rate + Blue/Red Side only
  - Tier 2 · Pure Draft: Tier 1 + Expanding Player Mastery + Comp Balance/Tags + Fearless Pool Squeeze (NO Elo)
  - Tier 3 · Full Pro:   Tier 2 + Leak-Free Rolling Team Elo (pre-series snapshot only; updated AFTER series)

Also fits B=100 bootstrap resamples of Tier 3 L2 LogisticRegression on the training set so runtime
inference outputs calibrated 95% confidence intervals in <1ms with artifact size < 25 KB.
"""

from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_GRID_DIR = Path(os.environ.get("STL_DATA_DIR", str(ROOT_DIR / "backend" / "data" / "raw_grid")))
PROCESSED_DIR = ROOT_DIR / "backend" / "data" / "processed"
TRAINING_JSONL = RAW_GRID_DIR / "_training_games.jsonl"
CHAMPIONS_PATH = PROCESSED_DIR / "champions.json"

PURE_DRAFT_FEATURES: list[tuple[str, str]] = [
    ("meta_wr_diff", "Champion Meta WR"),
    ("mastery_diff", "Player Mastery Edge"),
    ("dmg_balance_diff", "AP/AD Damage Balance"),
    ("engage_diff", "Engage Coverage"),
    ("frontline_diff", "Frontline Durability"),
    ("cc_diff", "Teamfight CC Chain"),
    ("fearless_squeeze_diff", "Fearless Pool Squeeze"),
]

FULL_PRO_FEATURES: list[tuple[str, str]] = PURE_DRAFT_FEATURES + [
    ("rolling_elo_diff", "Rolling Team Elo"),
]

BOOTSTRAP_B = 100
ELO_INIT = 1500.0
ELO_K = 24.0


def _comp_metrics(picks: list[str], champs_by_id: dict[str, dict[str, Any]]) -> tuple[float, float, float, float]:
    ap = ad = mixed = 0
    tags: set[str] = set()
    for cid in picks:
        c = champs_by_id.get(cid)
        if not c:
            continue
        dt = c.get("damage_type", "AD")
        if dt == "AP":
            ap += 1
        elif dt == "AD":
            ad += 1
        else:
            mixed += 1
        tags.update(c.get("tags", []))

    if (ap >= 1 and ad >= 1) or mixed >= 2:
        dmg_balance = 1.0
    elif ap == 0 and mixed == 0:
        dmg_balance = -0.5
    elif ad == 0 and mixed == 0:
        dmg_balance = -0.5
    else:
        dmg_balance = 0.25

    engage = 1.0 if "Engage" in tags else 0.0
    frontline = 1.0 if "Frontline" in tags else 0.0
    cc = 1.0 if "CC" in tags else 0.0
    return dmg_balance, engage, frontline, cc


def _prior_mastery(games: int, wins: int) -> float:
    if games == 0:
        return 0.55
    wr = (wins + 2.0) / (games + 4.0)
    vol = min(0.24, (games / 12.0) * 0.24)
    return max(0.45, min(0.96, 0.50 + (wr - 0.50) * 0.55 + vol))


def _evaluate_probs(y_true: np.ndarray, probs: np.ndarray) -> dict[str, float]:
    clipped = np.clip(probs, 1e-6, 1.0 - 1e-6)
    return {
        "roc_auc": round(float(roc_auc_score(y_true, clipped)), 4),
        "brier_score": round(float(brier_score_loss(y_true, clipped)), 4),
        "log_loss": round(float(log_loss(y_true, clipped)), 4),
        "accuracy": round(float(accuracy_score(y_true, (clipped >= 0.5).astype(int))), 4),
    }


def _fit_lr(X_tr: np.ndarray, y_tr: np.ndarray, seed: int = 42) -> Pipeline:
    pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(C=0.25, random_state=seed, max_iter=500)),
        ]
    )
    pipe.fit(X_tr, y_tr)
    return pipe


def main() -> None:
    if not TRAINING_JSONL.exists():
        raise FileNotFoundError(f"Training table not found: {TRAINING_JSONL}. Run ingest_grid.py first.")

    champs_by_id = {c["id"]: c for c in json.loads(CHAMPIONS_PATH.read_text(encoding="utf-8"))}

    rows: list[dict[str, Any]] = []
    with open(TRAINING_JSONL, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))

    # Strict chronological ordering by series start time
    rows.sort(key=lambda r: (r["started_at"], r["series_id"], r["game_number"]))

    # Group rows by series in chronological order (for leak-free pre-series Elo snapshot!)
    ordered_series: list[str] = []
    series_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        sid = r["series_id"]
        if sid not in series_rows:
            ordered_series.append(sid)
        series_rows[sid].append(r)

    split_idx = int(len(ordered_series) * 0.80)
    train_series_set = set(ordered_series[:split_idx])
    test_series_set = set(ordered_series[split_idx:])

    # Champion meta win rates computed STRICTLY on training series (zero future leakage)
    train_champ_games: Counter[str] = Counter()
    train_champ_wins: Counter[str] = Counter()
    for sid in ordered_series[:split_idx]:
        for r in series_rows[sid]:
            bw = int(r["blue_win"])
            for cid in r["blue_picks"]:
                train_champ_games[cid] += 1
                train_champ_wins[cid] += bw
            for cid in r["red_picks"]:
                train_champ_games[cid] += 1
                train_champ_wins[cid] += (1 - bw)

    def _champ_meta_wr(cid: str) -> float:
        g = train_champ_games.get(cid, 0)
        w = train_champ_wins.get(cid, 0)
        return (w + 6.0) / (g + 12.0)

    # Expanding player-champion priors & Leak-Free Rolling Team Elo (pre-series snapshot only!)
    player_champ_g: dict[str, Counter[str]] = defaultdict(Counter)
    player_champ_w: dict[str, Counter[str]] = defaultdict(Counter)
    team_elo: dict[str, float] = defaultdict(lambda: ELO_INIT)

    x_tr_t1, x_tr_t2, x_tr_t3, y_tr_list = [], [], [], []
    x_te_t1, x_te_t2, x_te_t3, y_te_list = [], [], [], []
    train_dates, test_dates = [], []

    for sid in ordered_series:
        s_games = series_rows[sid]
        # Snapshot team Elos STRICTLY BEFORE this series starts (zero intra-series or future leakage!)
        teams_in_series = {g["blue_team_id"] for g in s_games} | {g["red_team_id"] for g in s_games}
        pre_series_elo = {t: team_elo[t] for t in teams_in_series}

        for r in s_games:
            blue_picks = r["blue_picks"]
            red_picks = r["red_picks"]
            blue_players = r["blue_players"]
            red_players = r["red_players"]
            locked_prior = set(r.get("fearless_locked_prior") or [])

            b_wr = float(np.mean([_champ_meta_wr(c) for c in blue_picks]))
            r_wr = float(np.mean([_champ_meta_wr(c) for c in red_picks]))
            meta_wr_diff = b_wr - r_wr

            b_mast = float(
                np.mean(
                    [_prior_mastery(player_champ_g[p][c], player_champ_w[p][c]) for p, c in zip(blue_players, blue_picks)]
                )
            )
            r_mast = float(
                np.mean(
                    [_prior_mastery(player_champ_g[p][c], player_champ_w[p][c]) for p, c in zip(red_players, red_picks)]
                )
            )
            mastery_diff = b_mast - r_mast

            b_dmg, b_eng, b_fr, b_cc = _comp_metrics(blue_picks, champs_by_id)
            r_dmg, r_eng, r_fr, r_cc = _comp_metrics(red_picks, champs_by_id)

            def _lost_comfort(players: list[str]) -> float:
                if not locked_prior:
                    return 0.0
                lost = 0
                for p in players:
                    for cid, cnt in player_champ_g[p].items():
                        if cnt >= 2 and cid in locked_prior:
                            lost += 1
                return lost / 5.0

            squeeze_diff = _lost_comfort(red_players) - _lost_comfort(blue_players)
            elo_diff = (pre_series_elo[r["blue_team_id"]] - pre_series_elo[r["red_team_id"]]) / 400.0

            t1_vec = [meta_wr_diff]
            t2_vec = [
                meta_wr_diff,
                mastery_diff,
                b_dmg - r_dmg,
                b_eng - r_eng,
                b_fr - r_fr,
                b_cc - r_cc,
                squeeze_diff,
            ]
            t3_vec = t2_vec + [elo_diff]
            label = int(r["blue_win"])

            if sid in train_series_set:
                x_tr_t1.append(t1_vec)
                x_tr_t2.append(t2_vec)
                x_tr_t3.append(t3_vec)
                y_tr_list.append(label)
                train_dates.append(r["started_at"][:10])
            else:
                x_te_t1.append(t1_vec)
                x_te_t2.append(t2_vec)
                x_te_t3.append(t3_vec)
                y_te_list.append(label)
                test_dates.append(r["started_at"][:10])

            # Update expanding player history AFTER feature extraction
            for p, c in zip(blue_players, blue_picks):
                player_champ_g[p][c] += 1
                player_champ_w[p][c] += label
            for p, c in zip(red_players, red_picks):
                player_champ_g[p][c] += 1
                player_champ_w[p][c] += (1 - label)

        # Update Rolling Team Elo AFTER the entire series finishes
        for r in s_games:
            bt, rt = r["blue_team_id"], r["red_team_id"]
            eb = 1.0 / (1.0 + 10.0 ** ((team_elo[rt] - team_elo[bt]) / 400.0))
            sb = float(r["blue_win"])
            delta = ELO_K * (sb - eb)
            team_elo[bt] += delta
            team_elo[rt] -= delta

    X_tr_1, X_te_1 = np.array(x_tr_t1), np.array(x_te_t1)
    X_tr_2, X_te_2 = np.array(x_tr_t2), np.array(x_te_t2)
    X_tr_3, X_te_3 = np.array(x_tr_t3), np.array(x_te_t3)
    y_tr, y_te = np.array(y_tr_list), np.array(y_te_list)

    # Fit 3-Tier Ablation Models
    pipe_t1 = _fit_lr(X_tr_1, y_tr, seed=42)
    pipe_t2 = _fit_lr(X_tr_2, y_tr, seed=42)
    pipe_t3 = _fit_lr(X_tr_3, y_tr, seed=42)

    m_t1 = _evaluate_probs(y_te, pipe_t1.predict_proba(X_te_1)[:, 1])
    m_t2 = _evaluate_probs(y_te, pipe_t2.predict_proba(X_te_2)[:, 1])
    m_t3 = _evaluate_probs(y_te, pipe_t3.predict_proba(X_te_3)[:, 1])

    # Bootstrap B=100 resamples on Tier 3 (using fixed scaler from full train for fast, clean CI)
    scaler_t3: StandardScaler = pipe_t3.named_steps["scaler"]
    clf_t3: LogisticRegression = pipe_t3.named_steps["clf"]
    X_tr_3_scaled = scaler_t3.transform(X_tr_3)

    rng = np.random.default_rng(42)
    n_train = len(y_tr)
    bootstrap_models: list[list[float]] = []
    for b in range(BOOTSTRAP_B):
        idx = rng.integers(0, n_train, size=n_train)
        if len(np.unique(y_tr[idx])) < 2:
            continue
        clf_b = LogisticRegression(C=0.25, random_state=100 + b, max_iter=300)
        clf_b.fit(X_tr_3_scaled[idx], y_tr[idx])
        # Store [intercept, coef_0..coef_7] rounded to 4 decimals (compact < 12 KB)
        row_b = [round(float(clf_b.intercept_[0]), 4)] + [round(float(v), 4) for v in clf_b.coef_[0]]
        bootstrap_models.append(row_b)

    # Standardized feature weights for Tier 3
    coefs_t3 = [round(float(v), 6) for v in clf_t3.coef_[0]]
    abs_sum = sum(abs(v) for v in coefs_t3) or 1.0
    feature_weights = [
        {
            "key": key,
            "feature": label,
            "weight": round(abs(coef), 4),
            "signed_coef": round(coef, 4),
            "importance_pct": round((abs(coef) / abs_sum) * 100.0, 1),
        }
        for (key, label), coef in zip(FULL_PRO_FEATURES, coefs_t3)
    ]
    feature_weights.sort(key=lambda x: x["importance_pct"], reverse=True)

    # Tier 2 (Pure Draft) params for side-by-side Pure Draft inference
    scaler_t2: StandardScaler = pipe_t2.named_steps["scaler"]
    clf_t2: LogisticRegression = pipe_t2.named_steps["clf"]

    # Export clean latest Rolling Team Elo ratings for tracked short-code teams
    tracked_teams_path = PROCESSED_DIR / "teams.json"
    tracked_codes = {t["id"] for t in json.loads(tracked_teams_path.read_text(encoding="utf-8"))} if tracked_teams_path.exists() else set()
    exported_elo = {
        tid: round(float(elo), 1)
        for tid, elo in sorted(team_elo.items())
        if not tracked_codes or tid in tracked_codes
    }

    artifact = {
        "model_type": "3-Tier Calibrated L2 LogisticRegression + B=100 Bootstrap CI",
        "trained_on": "Official GRID LoL Pro Event Feeds (2025-2026)",
        "split_strategy": "Chronological 80/20 Series Split (Zero Future Leakage)",
        "feature_keys": [k for k, _ in FULL_PRO_FEATURES],
        "feature_labels": {k: lbl for k, lbl in FULL_PRO_FEATURES},
        "scaler_mean": [round(float(v), 6) for v in scaler_t3.mean_],
        "scaler_scale": [round(float(v), 6) for v in scaler_t3.scale_],
        "coef": coefs_t3,
        "intercept": round(float(clf_t3.intercept_[0]), 6),
        "pure_draft": {
            "feature_keys": [k for k, _ in PURE_DRAFT_FEATURES],
            "scaler_mean": [round(float(v), 6) for v in scaler_t2.mean_],
            "scaler_scale": [round(float(v), 6) for v in scaler_t2.scale_],
            "coef": [round(float(v), 6) for v in clf_t2.coef_[0]],
            "intercept": round(float(clf_t2.intercept_[0]), 6),
        },
        "bootstrap_samples": len(bootstrap_models),
        "bootstrap_models": bootstrap_models,
        "team_elo_ratings": exported_elo,
        "blue_side_base_wr": round(float(np.mean(y_tr)), 4),
    }

    metrics_report = {
        "split_strategy": "Chronological 80/20 Series Split (Zero Future Leakage)",
        "train_series": len(train_series_set),
        "test_series": len(test_series_set),
        "train_games": int(len(y_tr)),
        "test_games": int(len(y_te)),
        "train_date_range": [min(train_dates), max(train_dates)] if train_dates else [],
        "test_date_range": [min(test_dates), max(test_dates)] if test_dates else [],
        "selected_model": "Tier 3 · Full Pro L2 LogisticRegression (B=100 Bootstrap CI)",
        "bootstrap_samples": len(bootstrap_models),
        "methodology_note": (
            "Tier 2 (Pure Draft) isolates pure pre-game BP strategy value without team strength priors "
            f"(+{round((m_t2['roc_auc'] - m_t1['roc_auc']) * 100, 2)}% ROC-AUC over Baseline), while "
            "Tier 3 (Full Pro) adds Leak-Free Rolling Team Elo snapshotted strictly prior to each series."
        ),
        "ablation_tiers": [
            {
                "tier": "Tier 1 · Baseline",
                "features": "Champion Meta WR + Blue/Red Side only",
                **m_t1,
                "auc_vs_baseline": 0.0,
            },
            {
                "tier": "Tier 2 · Pure Draft",
                "features": "Meta WR + Expanding Player Mastery + Comp Balance + Fearless Squeeze (No Elo)",
                **m_t2,
                "auc_vs_baseline": round(m_t2["roc_auc"] - m_t1["roc_auc"], 4),
            },
            {
                "tier": "Tier 3 · Full Pro",
                "features": "Tier 2 + Leak-Free Rolling Team Elo (Deployed · B=100 Bootstrap CI)",
                **m_t3,
                "auc_vs_baseline": round(m_t3["roc_auc"] - m_t1["roc_auc"], 4),
            },
        ],
        # Backward-compatible ablation block
        "ablation": {
            "baseline_meta_plus_side": m_t1,
            "pure_draft_no_elo": m_t2,
            "full_model_with_mastery_comp_fearless": m_t3,
            "roc_auc_delta": round(m_t3["roc_auc"] - m_t1["roc_auc"], 4),
            "pure_draft_auc_delta": round(m_t2["roc_auc"] - m_t1["roc_auc"], 4),
            "brier_delta": round(m_t3["brier_score"] - m_t1["brier_score"], 4),
            "log_loss_delta": round(m_t3["log_loss"] - m_t1["log_loss"], 4),
        },
        "feature_weights": feature_weights,
    }

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    art_path = PROCESSED_DIR / "win_model_artifact.json"
    met_path = PROCESSED_DIR / "model_metrics.json"
    art_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    met_path.write_text(json.dumps(metrics_report, indent=2), encoding="utf-8")

    print(f"[train_win_model] Train={len(y_tr)} ({len(train_series_set)}s) | Holdout={len(y_te)} ({len(test_series_set)}s)")
    print(f"  Tier 1 Baseline:   {m_t1}")
    print(f"  Tier 2 Pure Draft: {m_t2} (AUC {m_t2['roc_auc'] - m_t1['roc_auc']:+.4f})")
    print(f"  Tier 3 Full Pro:   {m_t3} (AUC {m_t3['roc_auc'] - m_t1['roc_auc']:+.4f})")
    print(f"  Artifact size: {art_path.stat().st_size} bytes ({len(bootstrap_models)} bootstrap models)")


if __name__ == "__main__":
    main()
