"""Real GRID-trained L2 LogisticRegression win-probability & win-delta model.

Loads the lightweight JSON artifact (`backend/data/processed/win_model_artifact.json`)
trained chronologically on 1,697 real GRID LoL pro games (zero future leakage).
Falls back cleanly to baseline priors if the artifact is absent.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from app.schemas import Champion, Player

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
ARTIFACT_PATH = PROCESSED_DIR / "win_model_artifact.json"
METRICS_PATH = PROCESSED_DIR / "model_metrics.json"


def _sigmoid(x: float) -> float:
    x_clamped = max(-12.0, min(12.0, x))
    return 1.0 / (1.0 + math.exp(-x_clamped))


class WinDeltaModel:
    def __init__(self) -> None:
        self.artifact: dict[str, Any] = {}
        self.metrics: dict[str, Any] = {}
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        if ARTIFACT_PATH.exists():
            self.artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
        else:
            self.artifact = {
                "model_type": "L2 LogisticRegression (fallback prior)",
                "feature_keys": [
                    "meta_wr_diff", "mastery_diff", "dmg_balance_diff",
                    "engage_diff", "frontline_diff", "cc_diff", "fearless_squeeze_diff",
                ],
                "scaler_mean": [0.0] * 7,
                "scaler_scale": [1.0] * 7,
                "coef": [0.35, 0.40, 0.12, 0.10, 0.10, 0.08, 0.15],
                "intercept": 0.05,
                "blue_side_base_wr": 0.52,
            }
        if METRICS_PATH.exists():
            self.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    @staticmethod
    def _comp_signals(picks: list[Champion]) -> tuple[float, float, float, float]:
        ap = sum(1 for c in picks if c.damage_type == "AP")
        ad = sum(1 for c in picks if c.damage_type == "AD")
        mixed = sum(1 for c in picks if c.damage_type == "Mixed")
        tags = {t for c in picks for t in c.tags}

        if (ap >= 1 and ad >= 1) or mixed >= 2:
            dmg_balance = 1.0
        elif picks and ((ap == 0 and mixed == 0) or (ad == 0 and mixed == 0)):
            dmg_balance = -0.5
        else:
            dmg_balance = 0.25

        engage = 1.0 if "Engage" in tags else 0.0
        frontline = 1.0 if "Frontline" in tags else 0.0
        cc = 1.0 if "CC" in tags else 0.0
        return dmg_balance, engage, frontline, cc

    @staticmethod
    def _best_mastery(champ_id: str, players: list[Player]) -> float:
        best = 0.55
        for p in players:
            for e in p.champion_pool:
                if e.champion_id == champ_id and e.mastery_score > best:
                    best = e.mastery_score
        return best

    @staticmethod
    def _team_lost_comfort(players: list[Player], locked: set[str]) -> float:
        if not locked:
            return 0.0
        lost = 0
        for p in players:
            for e in p.champion_pool:
                if e.mastery_score >= 0.75 and e.champion_id in locked:
                    lost += 1
        return lost / 5.0

    def _score_vector(self, raw_vec: list[float]) -> float:
        means = self.artifact["scaler_mean"]
        scales = self.artifact["scaler_scale"]
        coefs = self.artifact["coef"]
        intercept = float(self.artifact["intercept"])

        z = intercept
        for x, m, s, c in zip(raw_vec, means, scales, coefs):
            denom = s if abs(s) > 1e-9 else 1.0
            z += ((x - m) / denom) * c
        return _sigmoid(z)

    def predict_blue_win_prob(
        self,
        blue_picks: list[Champion],
        red_picks: list[Champion],
        blue_players: list[Player],
        red_players: list[Player],
        fearless_locked: set[str],
        champ_macro: dict[str, dict[str, Any]] | None = None,
    ) -> float:
        def _wr(c: Champion) -> float:
            if champ_macro and c.id in champ_macro:
                return float(champ_macro[c.id].get("overall_win_rate", c.base_win_rate))
            return c.base_win_rate

        b_wr = float(np.mean([_wr(c) for c in blue_picks])) if blue_picks else 0.50
        r_wr = float(np.mean([_wr(c) for c in red_picks])) if red_picks else 0.50

        b_mast = float(np.mean([self._best_mastery(c.id, blue_players) for c in blue_picks])) if blue_picks else 0.62
        r_mast = float(np.mean([self._best_mastery(c.id, red_players) for c in red_picks])) if red_picks else 0.62

        b_dmg, b_eng, b_fr, b_cc = self._comp_signals(blue_picks)
        r_dmg, r_eng, r_fr, r_cc = self._comp_signals(red_picks)

        squeeze_diff = self._team_lost_comfort(red_players, fearless_locked) - self._team_lost_comfort(
            blue_players, fearless_locked
        )

        vec = [
            b_wr - r_wr,
            b_mast - r_mast,
            b_dmg - r_dmg,
            b_eng - r_eng,
            b_fr - r_fr,
            b_cc - r_cc,
            squeeze_diff,
        ]
        prob = self._score_vector(vec)
        return round(max(0.20, min(0.80, prob)), 3)

    def predict_win_delta(
        self,
        candidate: Champion,
        ally_picks: list[Champion],
        enemy_picks: list[Champion],
        acting_players: list[Player],
        enemy_players: list[Player],
        action_type: str,
        fearless_locked: set[str] | None = None,
        champ_macro: dict[str, dict[str, Any]] | None = None,
    ) -> tuple[float, dict[str, float]]:
        """Return (current_win_delta, interpretable_signals) using the GRID-trained LR model."""
        locked = fearless_locked or set()
        target_players = acting_players if action_type == "pick" else enemy_players
        ref_picks = ally_picks if action_type == "pick" else enemy_picks

        best_mastery = self._best_mastery(candidate.id, target_players)

        # Compute before vs after Blue-perspective probability (treating acting side as blue for delta)
        before_prob = self.predict_blue_win_prob(
            ally_picks, enemy_picks, acting_players, enemy_players, locked, champ_macro
        )
        if action_type == "pick":
            after_prob = self.predict_blue_win_prob(
                ally_picks + [candidate], enemy_picks, acting_players, enemy_players, locked, champ_macro
            )
            win_delta = after_prob - before_prob
        else:
            # Value of banning = how much enemy's win prob would increase if they got this pick
            enemy_with_cand = self.predict_blue_win_prob(
                ally_picks, enemy_picks + [candidate], acting_players, enemy_players, locked, champ_macro
            )
            win_delta = before_prob - enemy_with_cand

        # Component signals for human-readable reason tags
        ap_count = sum(1 for c in ref_picks if c.damage_type == "AP")
        ad_count = sum(1 for c in ref_picks if c.damage_type == "AD")
        dmg_balance_gain = 0.0
        if (candidate.damage_type == "AP" and ap_count == 0 and ad_count >= 1) or (
            candidate.damage_type == "AD" and ad_count == 0 and ap_count >= 1
        ):
            dmg_balance_gain = 0.45
        elif candidate.damage_type == "Mixed":
            dmg_balance_gain = 0.25

        ref_tags = {t for c in ref_picks for t in c.tags}
        signals = {
            "mastery": best_mastery,
            "dmg_balance_gain": dmg_balance_gain,
            "engage_gain": 1.0 if ("Engage" in candidate.tags and "Engage" not in ref_tags) else 0.0,
            "frontline_gain": 1.0 if ("Frontline" in candidate.tags and "Frontline" not in ref_tags) else 0.0,
            "cc_gain": 1.0 if ("CC" in candidate.tags and "CC" not in ref_tags) else 0.0,
            "flex_bonus": 1.0 if len(candidate.roles) >= 2 else 0.0,
            "player_matched": 1.0 if best_mastery > 0.55 else 0.0,
        }
        return round(float(win_delta), 4), signals

    def get_feature_weights(self) -> list[dict[str, Any]]:
        """Return real trained feature importance weights from model_metrics.json."""
        if self.metrics.get("feature_weights"):
            return [
                {
                    "feature": fw["feature"],
                    "weight": fw["weight"],
                    "importance_pct": fw["importance_pct"],
                    "description": f"Signed standardized LR coef: {fw['signed_coef']:+.4f}",
                }
                for fw in self.metrics["feature_weights"]
            ]
        coefs = self.artifact.get("coef", [])
        keys = self.artifact.get("feature_keys", [])
        total = sum(abs(c) for c in coefs) or 1.0
        return [
            {
                "feature": k,
                "weight": round(abs(c), 4),
                "importance_pct": round((abs(c) / total) * 100.0, 1),
                "description": f"Standardized coef {c:+.4f}",
            }
            for k, c in zip(keys, coefs)
        ]
