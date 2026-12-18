"""Train a chronologically split, zero-leakage scikit-learn win probability model on real GRID LoL data.

Strict chronological split (first 80% earliest series = Train, last 20% latest series = Holdout Test)
with expanding historical player mastery priors (zero future leakage).

Outputs lightweight artifacts (< 20 KB total) into `backend/data/processed/`:
  - win_model_artifact.json  (StandardScaler + L2 LogisticRegression coefficients for fast runtime inference)
  - model_metrics.json       (Holdout ROC-AUC, Brier Score, Log-Loss, Baseline vs. Full ablation, model comparison)
"""

from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_GRID_DIR = Path(os.environ.get("STL_DATA_DIR", str(ROOT_DIR / "backend" / "data" / "raw_grid")))
PROCESSED_DIR = ROOT_DIR / "backend" / "data" / "processed"
TRAINING_JSONL = RAW_GRID_DIR / "_training_games.jsonl"
CHAMPIONS_PATH = PROCESSED_DIR / "champions.json"

FEATURE_META: list[tuple[str, str]] = [
    ("meta_wr_diff", "Champion Meta Win Rate Delta (Blue - Red)"),
    ("mastery_diff", "Player Champion Mastery Delta (expanding prior)"),
    ("dmg_balance_diff", "AP/AD Damage Profile Balance Delta"),
    ("engage_diff", "Primary Engage Coverage Delta"),
    ("frontline_diff", "Frontline Durability Coverage Delta"),
    ("cc_diff", "Teamfight CC Chain Coverage Delta"),
    ("fearless_squeeze_diff", "Fearless Pool Squeeze Advantage (Blue - Red)"),
]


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

    # Balanced AP/AD composition gets +1.0, mono-damage gets -0.5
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

    # Split chronologically by unique series (80% earliest series = Train, 20% latest series = Holdout Test)
    ordered_series: list[str] = []
    seen_s: set[str] = set()
    for r in rows:
        sid = r["series_id"]
        if sid not in seen_s:
            seen_s.add(sid)
            ordered_series.append(sid)

    split_idx = int(len(ordered_series) * 0.80)
    train_series_set = set(ordered_series[:split_idx])
    test_series_set = set(ordered_series[split_idx:])

    # Compute champion meta win rates STRICTLY on training series (zero future leakage)
    train_champ_games: Counter[str] = Counter()
    train_champ_wins: Counter[str] = Counter()
    for r in rows:
        if r["series_id"] not in train_series_set:
            continue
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

    # Expanding player-champion history strictly BEFORE each game (zero leakage across time)
    player_champ_g: dict[str, Counter[str]] = defaultdict(Counter)
    player_champ_w: dict[str, Counter[str]] = defaultdict(Counter)

    x_train_full, x_train_base, y_train = [], [], []
    x_test_full, x_test_base, y_test = [], [], []

    train_dates, test_dates = [], []

    for r in rows:
        blue_picks = r["blue_picks"]
        red_picks = r["red_picks"]
        blue_players = r["blue_players"]
        red_players = r["red_players"]
        locked_prior = set(r.get("fearless_locked_prior") or [])

        # 1. Meta WR diff (from train set only)
        b_wr = float(np.mean([_champ_meta_wr(c) for c in blue_picks]))
        r_wr = float(np.mean([_champ_meta_wr(c) for c in red_picks]))
        meta_wr_diff = b_wr - r_wr

        # 2. Expanding prior player mastery diff
        b_mast = float(
            np.mean([_prior_mastery(player_champ_g[p][c], player_champ_w[p][c]) for p, c in zip(blue_players, blue_picks)])
        )
        r_mast = float(
            np.mean([_prior_mastery(player_champ_g[p][c], player_champ_w[p][c]) for p, c in zip(red_players, red_picks)])
        )
        mastery_diff = b_mast - r_mast

        # 3-6. Composition balance & tactical tag coverage
        b_dmg, b_eng, b_fr, b_cc = _comp_metrics(blue_picks, champs_by_id)
        r_dmg, r_eng, r_fr, r_cc = _comp_metrics(red_picks, champs_by_id)

        # 7. Fearless Pool Squeeze: how many prior-mastered champions (>= 3 games) each team lost to Fearless Lock
        def _lost_comfort(players: list[str]) -> float:
            if not locked_prior:
                return 0.0
            lost = 0
            for p in players:
                for cid, cnt in player_champ_g[p].items():
                    if cnt >= 2 and cid in locked_prior:
                        lost += 1
            return lost / 5.0

        # Positive when opponent lost more comfort champions than Blue
        fearless_squeeze_diff = _lost_comfort(red_players) - _lost_comfort(blue_players)

        base_vec = [meta_wr_diff]
        full_vec = [
            meta_wr_diff,
            mastery_diff,
            b_dmg - r_dmg,
            b_eng - r_eng,
            b_fr - r_fr,
            b_cc - r_cc,
            fearless_squeeze_diff,
        ]
        label = int(r["blue_win"])

        if r["series_id"] in train_series_set:
            x_train_base.append(base_vec)
            x_train_full.append(full_vec)
            y_train.append(label)
            train_dates.append(r["started_at"][:10])
        else:
            x_test_base.append(base_vec)
            x_test_full.append(full_vec)
            y_test.append(label)
            test_dates.append(r["started_at"][:10])

        # Update expanding player history AFTER extracting features for this game
        for p, c in zip(blue_players, blue_picks):
            player_champ_g[p][c] += 1
            player_champ_w[p][c] += label
        for p, c in zip(red_players, red_picks):
            player_champ_g[p][c] += 1
            player_champ_w[p][c] += (1 - label)

    X_tr_b, X_te_b = np.array(x_train_base), np.array(x_test_base)
    X_tr_f, X_te_f = np.array(x_train_full), np.array(x_test_full)
    y_tr, y_te = np.array(y_train), np.array(y_test)

    # 1. Baseline model (Champion Meta WR + Side Intercept only)
    baseline_pipe = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=0.5, random_state=42))])
    baseline_pipe.fit(X_tr_b, y_tr)
    base_metrics = _evaluate_probs(y_te, baseline_pipe.predict_proba(X_te_b)[:, 1])

    # 2. Full L2 Logistic Regression (primary production model: lightweight, calibrated, interpretable)
    full_lr = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=0.25, random_state=42))])
    full_lr.fit(X_tr_f, y_tr)
    full_lr_metrics = _evaluate_probs(y_te, full_lr.predict_proba(X_te_f)[:, 1])

    # 3. Benchmark comparisons on identical chronological Holdout set
    gb = GradientBoostingClassifier(n_estimators=60, max_depth=2, learning_rate=0.05, random_state=42)
    gb.fit(X_tr_f, y_tr)
    gb_metrics = _evaluate_probs(y_te, gb.predict_proba(X_te_f)[:, 1])

    rf = RandomForestClassifier(n_estimators=120, max_depth=4, min_samples_leaf=8, random_state=42)
    rf.fit(X_tr_f, y_tr)
    rf_metrics = _evaluate_probs(y_te, rf.predict_proba(X_te_f)[:, 1])

    # Extract standardized coefficients for lightweight JSON artifact
    scaler: StandardScaler = full_lr.named_steps["scaler"]
    clf: LogisticRegression = full_lr.named_steps["clf"]
    coefs = [round(float(v), 6) for v in clf.coef_[0]]
    abs_sum = sum(abs(v) for v in coefs) or 1.0

    feature_weights = [
        {
            "key": key,
            "feature": label,
            "weight": round(abs(coef), 4),
            "signed_coef": round(coef, 4),
            "importance_pct": round((abs(coef) / abs_sum) * 100.0, 1),
        }
        for (key, label), coef in zip(FEATURE_META, coefs)
    ]
    feature_weights.sort(key=lambda x: x["importance_pct"], reverse=True)

    artifact = {
        "model_type": "StandardScaler + L2 LogisticRegression (scikit-learn)",
        "trained_on": "Official GRID LoL Pro Event Feeds (2025-2026)",
        "split_strategy": "Chronological 80/20 Series Split (Zero Future Leakage)",
        "feature_keys": [k for k, _ in FEATURE_META],
        "scaler_mean": [round(float(v), 6) for v in scaler.mean_],
        "scaler_scale": [round(float(v), 6) for v in scaler.scale_],
        "coef": coefs,
        "intercept": round(float(clf.intercept_[0]), 6),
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
        "selected_model": "L2 LogisticRegression (Calibrated)",
        "ablation": {
            "baseline_meta_plus_side": base_metrics,
            "full_model_with_mastery_comp_fearless": full_lr_metrics,
            "roc_auc_delta": round(full_lr_metrics["roc_auc"] - base_metrics["roc_auc"], 4),
            "brier_delta": round(full_lr_metrics["brier_score"] - base_metrics["brier_score"], 4),
            "log_loss_delta": round(full_lr_metrics["log_loss"] - base_metrics["log_loss"], 4),
        },
        "model_comparison_holdout": {
            "L2_LogisticRegression": full_lr_metrics,
            "GradientBoosting": gb_metrics,
            "RandomForest": rf_metrics,
        },
        "feature_weights": feature_weights,
    }

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    art_path = PROCESSED_DIR / "win_model_artifact.json"
    met_path = PROCESSED_DIR / "model_metrics.json"
    art_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    met_path.write_text(json.dumps(metrics_report, indent=2), encoding="utf-8")

    print(
        f"[train_win_model] Train={len(y_tr)} games ({len(train_series_set)} series) | "
        f"Holdout={len(y_te)} games ({len(test_series_set)} series)"
    )
    print(f"  Baseline Holdout: {base_metrics}")
    print(f"  Full LR Holdout:  {full_lr_metrics} (AUC delta={metrics_report['ablation']['roc_auc_delta']:+.4f})")
    print(f"  GB Holdout:       {gb_metrics}")
    print(f"  RF Holdout:       {rf_metrics}")
    print(f"  Saved {art_path.name} ({art_path.stat().st_size} bytes) & {met_path.name}")


if __name__ == "__main__":
    main()
