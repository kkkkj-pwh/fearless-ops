"""Lightweight ML composition win-delta model (scikit-learn LogisticRegression).

Evaluates how much adding or banning a candidate champion shifts the acting team's
expected win probability in the current game based on:
- Champion base win rate
- Player mastery score for the acting (or opposing, on ban) roster
- Team AP/AD damage balance
- Frontline / Engage / CC composition coverage
- Flex potential across multiple roles
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from app.schemas import Champion, Player


class WinDeltaModel:
    def __init__(self) -> None:
        self._model = self._build_baseline_model()

    @staticmethod
    def _build_baseline_model() -> LogisticRegression:
        """Fit a deterministic, fast logistic model on synthetic pro-draft feature priors."""
        rng = np.random.default_rng(42)
        n_samples = 600
        # Features: [base_wr_centered, mastery, dmg_balance_gain, engage_gain, frontline_gain, cc_gain, flex_bonus]
        x = np.column_stack(
            [
                rng.normal(0.0, 0.02, n_samples),
                rng.uniform(0.50, 0.95, n_samples),
                rng.uniform(-0.2, 0.5, n_samples),
                rng.binomial(1, 0.45, n_samples),
                rng.binomial(1, 0.45, n_samples),
                rng.binomial(1, 0.55, n_samples),
                rng.binomial(1, 0.30, n_samples),
            ]
        )
        true_weights = np.array([18.0, 2.2, 1.4, 0.55, 0.50, 0.45, 0.25])
        logits = x @ true_weights - 2.1 + rng.normal(0.0, 0.25, n_samples)
        y = (logits > 0).astype(int)

        clf = LogisticRegression(random_state=42)
        clf.fit(x, y)
        return clf

    def _extract_features(
        self,
        candidate: Champion,
        ally_picks: list[Champion],
        player_mastery: float,
    ) -> np.ndarray:
        base_wr_centered = candidate.base_win_rate - 0.50

        ap_count = sum(1 for c in ally_picks if c.damage_type == "AP")
        ad_count = sum(1 for c in ally_picks if c.damage_type == "AD")
        dmg_balance_gain = 0.0
        if candidate.damage_type == "AP" and ap_count == 0 and ad_count >= 1:
            dmg_balance_gain = 0.45
        elif candidate.damage_type == "AD" and ad_count == 0 and ap_count >= 1:
            dmg_balance_gain = 0.45
        elif candidate.damage_type == "Mixed":
            dmg_balance_gain = 0.25
        elif (candidate.damage_type == "AP" and ap_count >= 3) or (
            candidate.damage_type == "AD" and ad_count >= 3
        ):
            dmg_balance_gain = -0.20

        ally_tags = {t for c in ally_picks for t in c.tags}
        engage_gain = 1.0 if ("Engage" in candidate.tags and "Engage" not in ally_tags) else 0.0
        frontline_gain = 1.0 if ("Frontline" in candidate.tags and "Frontline" not in ally_tags) else 0.0
        cc_gain = 1.0 if ("CC" in candidate.tags and "CC" not in ally_tags) else 0.0
        flex_bonus = 1.0 if len(candidate.roles) >= 2 else 0.0

        return np.array(
            [[base_wr_centered, player_mastery, dmg_balance_gain, engage_gain, frontline_gain, cc_gain, flex_bonus]],
            dtype=float,
        )

    def predict_win_delta(
        self,
        candidate: Champion,
        ally_picks: list[Champion],
        enemy_picks: list[Champion],
        acting_players: list[Player],
        enemy_players: list[Player],
        action_type: str,
    ) -> tuple[float, dict[str, float]]:
        """Return (win_delta in percentage points e.g. +0.032, component_signals)."""
        target_players = acting_players if action_type == "pick" else enemy_players
        ref_picks = ally_picks if action_type == "pick" else enemy_picks

        best_mastery = 0.58
        best_player_name = ""
        for p in target_players:
            for entry in p.champion_pool:
                if entry.champion_id == candidate.id and entry.mastery_score > best_mastery:
                    best_mastery = entry.mastery_score
                    best_player_name = p.name

        feats = self._extract_features(candidate, ref_picks, best_mastery)
        prob = float(self._model.predict_proba(feats)[0, 1])
        # Center around 0.50 and scale to realistic single-pick win-rate delta (-0.06 .. +0.08)
        win_delta = round((prob - 0.50) * 0.14, 4)

        signals = {
            "mastery": best_mastery,
            "dmg_balance_gain": float(feats[0, 2]),
            "engage_gain": float(feats[0, 3]),
            "frontline_gain": float(feats[0, 4]),
            "cc_gain": float(feats[0, 5]),
            "flex_bonus": float(feats[0, 6]),
            "player_matched": 1.0 if best_player_name else 0.0,
        }
        return win_delta, signals

    def get_feature_weights(self) -> list[dict]:
        """Expose normalized feature importance weights for the Model & Data Transparency panel."""
        # Scale raw logistic coefficients by typical feature std so importance reflects real contribution
        specs = [
            ("Champion Mastery", 0.14, "Player comfort & win-rate history on candidate pick"),
            ("Base Meta Win Rate", 0.02, "Patch baseline competitive win rate"),
            ("AP/AD Damage Split", 0.25, "Prevents full-AD or full-AP damage vulnerability"),
            ("Engage Coverage", 0.50, "Primary teamfight initiation availability"),
            ("Frontline Durability", 0.50, "Tank/bruiser peel and zone control"),
            ("Teamfight CC Chain", 0.50, "Layered crowd-control synergy"),
            ("Multi-Role Flex Value", 0.45, "Draft ambiguity across 2+ lanes"),
        ]
        # Order in _build_baseline_model: [base_wr, mastery, dmg_balance, engage, frontline, cc, flex]
        raw_coefs = self._model.coef_[0]
        ordered = [
            (specs[0][0], abs(float(raw_coefs[1])) * specs[0][1], specs[0][2]),
            (specs[1][0], abs(float(raw_coefs[0])) * specs[1][1], specs[1][2]),
            (specs[2][0], abs(float(raw_coefs[2])) * specs[2][1], specs[2][2]),
            (specs[3][0], abs(float(raw_coefs[3])) * specs[3][1], specs[3][2]),
            (specs[4][0], abs(float(raw_coefs[4])) * specs[4][1], specs[4][2]),
            (specs[5][0], abs(float(raw_coefs[5])) * specs[5][1], specs[5][2]),
            (specs[6][0], abs(float(raw_coefs[6])) * specs[6][1], specs[6][2]),
        ]
        total = sum(v for _, v, _ in ordered) or 1.0
        result = [
            {
                "feature": name,
                "weight": round(val, 4),
                "importance_pct": round((val / total) * 100, 1),
                "description": desc,
            }
            for name, val, desc in ordered
        ]
        result.sort(key=lambda x: x["importance_pct"], reverse=True)
        return result
