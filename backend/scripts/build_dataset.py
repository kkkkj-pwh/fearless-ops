"""Build processed pro-esports dataset for FearlessOps.

Supports two modes:
1. If Oracle's Elixir CSV files exist in `data/raw/*.csv`, aggregates team 0-15 min
   macro metrics and player champion pools from CSV via pandas.
2. Otherwise (zero-setup hackathon mode), generates high-fidelity, deterministic
   pro-scene datasets for LCS contenders (Cloud9, FlyQuest, Team Liquid, 100 Thieves)
   and the `Instant Demo: Cloud9 vs. FlyQuest (BO5 Game 3)` series state.

Outputs into `backend/data/processed/`:
- teams.json
- players.json
- scouting.json
- demo_series.json
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
CHAMPIONS_PATH = PROCESSED_DIR / "champions.json"


TEAMS_DATA: list[dict[str, Any]] = [
    {
        "id": "C9",
        "name": "Cloud9",
        "short_name": "C9",
        "region": "LTA North",
        "primary_color": "#00AEEF",
        "roster": ["c9_thanatos", "c9_blaber", "c9_loki", "c9_zven", "c9_vulcan"],
    },
    {
        "id": "FLY",
        "name": "FlyQuest",
        "short_name": "FLY",
        "region": "LTA North",
        "primary_color": "#10B981",
        "roster": ["fly_bwipo", "fly_inspired", "fly_quad", "fly_massu", "fly_busio"],
    },
    {
        "id": "TL",
        "name": "Team Liquid",
        "short_name": "TL",
        "region": "LTA North",
        "primary_color": "#1E40AF",
        "roster": ["tl_impact", "tl_umti", "tl_apa", "tl_yeon", "tl_corejj"],
    },
    {
        "id": "100T",
        "name": "100 Thieves",
        "short_name": "100T",
        "region": "LTA North",
        "primary_color": "#EF4444",
        "roster": ["100t_sniper", "100t_river", "100t_quid", "100t_fbi", "100t_eyla"],
    },
]


PLAYERS_DATA: list[dict[str, Any]] = [
    # Cloud9
    {
        "player_id": "c9_thanatos",
        "name": "Thanatos",
        "team_id": "C9",
        "role": "top",
        "champion_pool": [
            {"champion_id": "KSante", "games": 14, "win_rate": 0.714, "mastery_score": 0.91},
            {"champion_id": "Jax", "games": 11, "win_rate": 0.636, "mastery_score": 0.85},
            {"champion_id": "Gnar", "games": 10, "win_rate": 0.650, "mastery_score": 0.82},
            {"champion_id": "Aatrox", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Ornn", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Renekton", "games": 6, "win_rate": 0.600, "mastery_score": 0.71},
            {"champion_id": "Rumble", "games": 5, "win_rate": 0.600, "mastery_score": 0.68},
            {"champion_id": "Camille", "games": 4, "win_rate": 0.500, "mastery_score": 0.64},
        ],
    },
    {
        "player_id": "c9_blaber",
        "name": "Blaber",
        "team_id": "C9",
        "role": "jng",
        "champion_pool": [
            {"champion_id": "Viego", "games": 13, "win_rate": 0.692, "mastery_score": 0.90},
            {"champion_id": "Sejuani", "games": 12, "win_rate": 0.667, "mastery_score": 0.86},
            {"champion_id": "Vi", "games": 10, "win_rate": 0.600, "mastery_score": 0.82},
            {"champion_id": "XinZhao", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Maokai", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Nocturne", "games": 6, "win_rate": 0.600, "mastery_score": 0.70},
            {"champion_id": "LeeSin", "games": 5, "win_rate": 0.550, "mastery_score": 0.67},
            {"champion_id": "JarvanIV", "games": 4, "win_rate": 0.500, "mastery_score": 0.63},
        ],
    },
    {
        "player_id": "c9_loki",
        "name": "Loki",
        "team_id": "C9",
        "role": "mid",
        "champion_pool": [
            {"champion_id": "Azir", "games": 15, "win_rate": 0.733, "mastery_score": 0.92},
            {"champion_id": "Orianna", "games": 12, "win_rate": 0.667, "mastery_score": 0.87},
            {"champion_id": "Ahri", "games": 10, "win_rate": 0.700, "mastery_score": 0.83},
            {"champion_id": "Sylas", "games": 9, "win_rate": 0.625, "mastery_score": 0.78},
            {"champion_id": "Taliyah", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Yone", "games": 5, "win_rate": 0.550, "mastery_score": 0.69},
            {"champion_id": "Viktor", "games": 4, "win_rate": 0.500, "mastery_score": 0.65},
            {"champion_id": "Syndra", "games": 4, "win_rate": 0.500, "mastery_score": 0.62},
        ],
    },
    {
        "player_id": "c9_zven",
        "name": "Zven",
        "team_id": "C9",
        "role": "bot",
        "champion_pool": [
            {"champion_id": "Varus", "games": 14, "win_rate": 0.714, "mastery_score": 0.89},
            {"champion_id": "Jinx", "games": 11, "win_rate": 0.700, "mastery_score": 0.85},
            {"champion_id": "Ezreal", "games": 10, "win_rate": 0.640, "mastery_score": 0.81},
            {"champion_id": "Xayah", "games": 9, "win_rate": 0.625, "mastery_score": 0.78},
            {"champion_id": "Ashe", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Kaisa", "games": 6, "win_rate": 0.600, "mastery_score": 0.71},
            {"champion_id": "Jhin", "games": 5, "win_rate": 0.550, "mastery_score": 0.67},
            {"champion_id": "Caitlyn", "games": 4, "win_rate": 0.500, "mastery_score": 0.64},
        ],
    },
    {
        "player_id": "c9_vulcan",
        "name": "Vulcan",
        "team_id": "C9",
        "role": "sup",
        "champion_pool": [
            {"champion_id": "Rell", "games": 14, "win_rate": 0.714, "mastery_score": 0.90},
            {"champion_id": "Nautilus", "games": 12, "win_rate": 0.667, "mastery_score": 0.86},
            {"champion_id": "Rakan", "games": 11, "win_rate": 0.636, "mastery_score": 0.83},
            {"champion_id": "Alistar", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Braum", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Leona", "games": 6, "win_rate": 0.600, "mastery_score": 0.71},
            {"champion_id": "Thresh", "games": 5, "win_rate": 0.550, "mastery_score": 0.68},
            {"champion_id": "Poppy", "games": 4, "win_rate": 0.500, "mastery_score": 0.64},
        ],
    },
    # FlyQuest
    {
        "player_id": "fly_bwipo",
        "name": "Bwipo",
        "team_id": "FLY",
        "role": "top",
        "champion_pool": [
            {"champion_id": "Renekton", "games": 13, "win_rate": 0.692, "mastery_score": 0.89},
            {"champion_id": "Rumble", "games": 11, "win_rate": 0.636, "mastery_score": 0.85},
            {"champion_id": "Urgot", "games": 10, "win_rate": 0.750, "mastery_score": 0.83},
            {"champion_id": "Gnar", "games": 9, "win_rate": 0.625, "mastery_score": 0.79},
            {"champion_id": "Mordekaiser", "games": 8, "win_rate": 0.667, "mastery_score": 0.76},
            {"champion_id": "Ornn", "games": 6, "win_rate": 0.580, "mastery_score": 0.70},
            {"champion_id": "Gragas", "games": 5, "win_rate": 0.560, "mastery_score": 0.67},
            {"champion_id": "Sion", "games": 4, "win_rate": 0.500, "mastery_score": 0.63},
        ],
    },
    {
        "player_id": "fly_inspired",
        "name": "Inspired",
        "team_id": "FLY",
        "role": "jng",
        "champion_pool": [
            {"champion_id": "Skarner", "games": 12, "win_rate": 0.750, "mastery_score": 0.91},
            {"champion_id": "Zyra", "games": 11, "win_rate": 0.700, "mastery_score": 0.87},
            {"champion_id": "Ivern", "games": 10, "win_rate": 0.778, "mastery_score": 0.84},
            {"champion_id": "Lillia", "games": 9, "win_rate": 0.667, "mastery_score": 0.80},
            {"champion_id": "Maokai", "games": 8, "win_rate": 0.625, "mastery_score": 0.77},
            {"champion_id": "Sejuani", "games": 6, "win_rate": 0.580, "mastery_score": 0.71},
            {"champion_id": "Viego", "games": 5, "win_rate": 0.560, "mastery_score": 0.68},
            {"champion_id": "Brand", "games": 4, "win_rate": 0.500, "mastery_score": 0.64},
        ],
    },
    {
        "player_id": "fly_quad",
        "name": "Quad",
        "team_id": "FLY",
        "role": "mid",
        "champion_pool": [
            {"champion_id": "Orianna", "games": 14, "win_rate": 0.714, "mastery_score": 0.90},
            {"champion_id": "Azir", "games": 12, "win_rate": 0.667, "mastery_score": 0.86},
            {"champion_id": "Cassiopeia", "games": 10, "win_rate": 0.778, "mastery_score": 0.84},
            {"champion_id": "Hwei", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Taliyah", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Syndra", "games": 5, "win_rate": 0.560, "mastery_score": 0.70},
            {"champion_id": "Viktor", "games": 4, "win_rate": 0.500, "mastery_score": 0.66},
            {"champion_id": "Corki", "games": 4, "win_rate": 0.500, "mastery_score": 0.63},
        ],
    },
    {
        "player_id": "fly_massu",
        "name": "Massu",
        "team_id": "FLY",
        "role": "bot",
        "champion_pool": [
            {"champion_id": "Kaisa", "games": 14, "win_rate": 0.714, "mastery_score": 0.90},
            {"champion_id": "Kalista", "games": 11, "win_rate": 0.727, "mastery_score": 0.86},
            {"champion_id": "Ezreal", "games": 10, "win_rate": 0.667, "mastery_score": 0.82},
            {"champion_id": "Zeri", "games": 9, "win_rate": 0.625, "mastery_score": 0.79},
            {"champion_id": "Ashe", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Varus", "games": 6, "win_rate": 0.580, "mastery_score": 0.71},
            {"champion_id": "Xayah", "games": 5, "win_rate": 0.560, "mastery_score": 0.67},
            {"champion_id": "Jhin", "games": 4, "win_rate": 0.500, "mastery_score": 0.64},
        ],
    },
    {
        "player_id": "fly_busio",
        "name": "Busio",
        "team_id": "FLY",
        "role": "sup",
        "champion_pool": [
            {"champion_id": "Rell", "games": 13, "win_rate": 0.692, "mastery_score": 0.89},
            {"champion_id": "Renata", "games": 11, "win_rate": 0.700, "mastery_score": 0.85},
            {"champion_id": "Rakan", "games": 10, "win_rate": 0.667, "mastery_score": 0.82},
            {"champion_id": "Bard", "games": 9, "win_rate": 0.625, "mastery_score": 0.78},
            {"champion_id": "Braum", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Leona", "games": 6, "win_rate": 0.560, "mastery_score": 0.70},
            {"champion_id": "Alistar", "games": 5, "win_rate": 0.550, "mastery_score": 0.67},
            {"champion_id": "Milio", "games": 4, "win_rate": 0.500, "mastery_score": 0.64},
        ],
    },
    # Team Liquid
    {
        "player_id": "tl_impact",
        "name": "Impact",
        "team_id": "TL",
        "role": "top",
        "champion_pool": [
            {"champion_id": "KSante", "games": 16, "win_rate": 0.750, "mastery_score": 0.93},
            {"champion_id": "Renekton", "games": 12, "win_rate": 0.667, "mastery_score": 0.86},
            {"champion_id": "Ornn", "games": 10, "win_rate": 0.700, "mastery_score": 0.84},
            {"champion_id": "Rumble", "games": 9, "win_rate": 0.667, "mastery_score": 0.80},
            {"champion_id": "Gnar", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
        ],
    },
    {
        "player_id": "tl_umti",
        "name": "UmTi",
        "team_id": "TL",
        "role": "jng",
        "champion_pool": [
            {"champion_id": "Sejuani", "games": 15, "win_rate": 0.733, "mastery_score": 0.90},
            {"champion_id": "Maokai", "games": 13, "win_rate": 0.692, "mastery_score": 0.87},
            {"champion_id": "Vi", "games": 10, "win_rate": 0.600, "mastery_score": 0.80},
            {"champion_id": "Skarner", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "Poppy", "games": 7, "win_rate": 0.571, "mastery_score": 0.72},
        ],
    },
    {
        "player_id": "tl_apa",
        "name": "APA",
        "team_id": "TL",
        "role": "mid",
        "champion_pool": [
            {"champion_id": "Ziggs", "games": 14, "win_rate": 0.786, "mastery_score": 0.93},
            {"champion_id": "Neeko", "games": 12, "win_rate": 0.750, "mastery_score": 0.89},
            {"champion_id": "Tristana", "games": 11, "win_rate": 0.636, "mastery_score": 0.83},
            {"champion_id": "Taliyah", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Corki", "games": 7, "win_rate": 0.571, "mastery_score": 0.73},
        ],
    },
    {
        "player_id": "tl_yeon",
        "name": "Yeon",
        "team_id": "TL",
        "role": "bot",
        "champion_pool": [
            {"champion_id": "Varus", "games": 14, "win_rate": 0.714, "mastery_score": 0.89},
            {"champion_id": "Kalista", "games": 12, "win_rate": 0.750, "mastery_score": 0.88},
            {"champion_id": "Ashe", "games": 10, "win_rate": 0.700, "mastery_score": 0.82},
            {"champion_id": "Kaisa", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Lucian", "games": 7, "win_rate": 0.571, "mastery_score": 0.73},
        ],
    },
    {
        "player_id": "tl_corejj",
        "name": "CoreJJ",
        "team_id": "TL",
        "role": "sup",
        "champion_pool": [
            {"champion_id": "Rell", "games": 15, "win_rate": 0.733, "mastery_score": 0.91},
            {"champion_id": "Leona", "games": 12, "win_rate": 0.750, "mastery_score": 0.88},
            {"champion_id": "Rakan", "games": 10, "win_rate": 0.700, "mastery_score": 0.83},
            {"champion_id": "Braum", "games": 8, "win_rate": 0.625, "mastery_score": 0.76},
            {"champion_id": "TahmKench", "games": 7, "win_rate": 0.714, "mastery_score": 0.75},
        ],
    },
    # 100 Thieves
    {
        "player_id": "100t_sniper",
        "name": "Sniper",
        "team_id": "100T",
        "role": "top",
        "champion_pool": [
            {"champion_id": "Riven", "games": 10, "win_rate": 0.700, "mastery_score": 0.86},
            {"champion_id": "Aatrox", "games": 12, "win_rate": 0.667, "mastery_score": 0.85},
            {"champion_id": "KSante", "games": 11, "win_rate": 0.636, "mastery_score": 0.81},
            {"champion_id": "Jax", "games": 9, "win_rate": 0.667, "mastery_score": 0.78},
            {"champion_id": "Gnar", "games": 7, "win_rate": 0.571, "mastery_score": 0.72},
        ],
    },
    {
        "player_id": "100t_river",
        "name": "River",
        "team_id": "100T",
        "role": "jng",
        "champion_pool": [
            {"champion_id": "LeeSin", "games": 13, "win_rate": 0.692, "mastery_score": 0.88},
            {"champion_id": "Vi", "games": 12, "win_rate": 0.667, "mastery_score": 0.85},
            {"champion_id": "Viego", "games": 10, "win_rate": 0.600, "mastery_score": 0.80},
            {"champion_id": "XinZhao", "games": 9, "win_rate": 0.667, "mastery_score": 0.78},
            {"champion_id": "Sejuani", "games": 7, "win_rate": 0.571, "mastery_score": 0.72},
        ],
    },
    {
        "player_id": "100t_quid",
        "name": "Quid",
        "team_id": "100T",
        "role": "mid",
        "champion_pool": [
            {"champion_id": "Ahri", "games": 14, "win_rate": 0.714, "mastery_score": 0.90},
            {"champion_id": "Azir", "games": 12, "win_rate": 0.667, "mastery_score": 0.85},
            {"champion_id": "Yone", "games": 10, "win_rate": 0.700, "mastery_score": 0.83},
            {"champion_id": "Sylas", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Orianna", "games": 8, "win_rate": 0.625, "mastery_score": 0.75},
        ],
    },
    {
        "player_id": "100t_fbi",
        "name": "FBI",
        "team_id": "100T",
        "role": "bot",
        "champion_pool": [
            {"champion_id": "Jinx", "games": 13, "win_rate": 0.692, "mastery_score": 0.88},
            {"champion_id": "Varus", "games": 11, "win_rate": 0.636, "mastery_score": 0.83},
            {"champion_id": "Kaisa", "games": 10, "win_rate": 0.600, "mastery_score": 0.79},
            {"champion_id": "Jhin", "games": 9, "win_rate": 0.667, "mastery_score": 0.77},
            {"champion_id": "Xayah", "games": 7, "win_rate": 0.571, "mastery_score": 0.72},
        ],
    },
    {
        "player_id": "100t_eyla",
        "name": "Eyla",
        "team_id": "100T",
        "role": "sup",
        "champion_pool": [
            {"champion_id": "Nautilus", "games": 13, "win_rate": 0.692, "mastery_score": 0.87},
            {"champion_id": "Rell", "games": 11, "win_rate": 0.636, "mastery_score": 0.83},
            {"champion_id": "Alistar", "games": 9, "win_rate": 0.667, "mastery_score": 0.79},
            {"champion_id": "Rakan", "games": 8, "win_rate": 0.625, "mastery_score": 0.75},
            {"champion_id": "Renata", "games": 6, "win_rate": 0.667, "mastery_score": 0.71},
        ],
    },
]


SCOUTING_DATA: dict[str, dict[str, Any]] = {
    "FLY": {
        "team_id": "FLY",
        "team_name": "FlyQuest",
        "sample_games": 32,
        "metrics_0_15": {
            "voidgrubs_rate": 0.688,
            "dragons_rate": 0.438,
            "objective_priority": "Voidgrubs-Heavy",
            "gd15": 1140,
            "first_blood_rate": 0.625,
            "lane_resource_tilt": {"top": 0.38, "mid": 0.34, "bot": 0.28},
        },
        "counter_takeaways": [
            "FLY secures 68.8% of early Voidgrubs (vs. 43.8% Dragons); lane-swap or concede 1st Dragon at 6:00 to contest 3-Grub spawn and halt Bwipo's turret snowball.",
            "FLY posts a 62.5% First Blood rate with 38% Top resource tilt; Inspired paths bot-to-top 72% of games—ward tri-brush and respect level-3 top dives at 3:15.",
            "Despite +1140 Avg GD@15, FLY plays weak-side Bot (28% resource tilt); draft a high-prio bot duo to punish plates and stack early Dragons before 10:00.",
        ],
    },
    "C9": {
        "team_id": "C9",
        "team_name": "Cloud9",
        "sample_games": 30,
        "metrics_0_15": {
            "voidgrubs_rate": 0.567,
            "dragons_rate": 0.600,
            "objective_priority": "Balanced-Dragon",
            "gd15": 1380,
            "first_blood_rate": 0.667,
            "lane_resource_tilt": {"top": 0.32, "mid": 0.37, "bot": 0.31},
        },
        "counter_takeaways": [
            "C9 leads with 66.7% First Blood and +1380 Avg GD@15 via league-high Mid-Jungle tempo (37% Mid tilt); prioritize early mid-river vision control.",
            "C9 favors 1st Dragon (60.0%) over Voidgrubs (56.7%) using mid-bot priority at 5:30; ban Blaber's tempo junglers (Viego/Vi) if drafting scaling mid.",
            "In Fearless Game 3+, C9's control-mage mid pool narrows quickly; target-banning Azir/Orianna in Ban Phase 1 forces lower-comfort melee picks.",
        ],
    },
    "TL": {
        "team_id": "TL",
        "team_name": "Team Liquid",
        "sample_games": 34,
        "metrics_0_15": {
            "voidgrubs_rate": 0.618,
            "dragons_rate": 0.588,
            "objective_priority": "Structured-Dual",
            "gd15": 1520,
            "first_blood_rate": 0.588,
            "lane_resource_tilt": {"top": 0.27, "mid": 0.35, "bot": 0.38},
        },
        "counter_takeaways": [
            "TL funnels 38% resource tilt into Bot with +1520 Avg GD@15; CoreJJ and UmTi hover bot river pre-6:00—deny Kalista/Varus to break their lane prio.",
            "TL balances Voidgrubs (61.8%) and Dragons (58.8%) with low-variance macro; ban APA's siege picks (Ziggs/Neeko) to prevent 14-minute outer turret sweeps.",
            "Impact absorbs pressure on 27% Top resource share; avoid over-investing top dives and save engage tools for mid-bot 4v4 skirmishes.",
        ],
    },
    "100T": {
        "team_id": "100T",
        "team_name": "100 Thieves",
        "sample_games": 28,
        "metrics_0_15": {
            "voidgrubs_rate": 0.536,
            "dragons_rate": 0.500,
            "objective_priority": "Skirmish-Driven",
            "gd15": 420,
            "first_blood_rate": 0.607,
            "lane_resource_tilt": {"top": 0.36, "mid": 0.36, "bot": 0.28},
        },
        "counter_takeaways": [
            "100T converts 60.7% First Blood into only +420 Avg GD@15, relying on River + Quid skirmishes (36% Top/Mid tilt); trade objectives cross-map to bleed their tempo.",
            "100T leaves Bot weak-side (28% resource tilt), conceding early bot plates; draft lane-dominant ADC/Sup to build a 1500+ gold lead before 10:00.",
            "River's dive-jungle pool (LeeSin/Vi/XinZhao) depletes rapidly in Fearless BO5; locking 2 early severely limits their primary engage.",
        ],
    },
}


DEMO_SERIES: dict[str, Any] = {
    "series_id": "demo-c9-vs-fly-bo5",
    "title": "Instant Demo: Cloud9 vs. FlyQuest (BO5 Game 3)",
    "patch": "latest",
    "best_of": 5,
    "blue_team_id": "C9",
    "red_team_id": "FLY",
    "current_game": 3,
    "score": {"C9": 1, "FLY": 1},
    "previous_games": [
        {
            "game_number": 1,
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "winner_team_id": "C9",
            "blue_picks": ["KSante", "Viego", "Azir", "Varus", "Rell"],
            "red_picks": ["Renekton", "Skarner", "Orianna", "Kaisa", "Rakan"],
        },
        {
            "game_number": 2,
            "blue_team_id": "FLY",
            "red_team_id": "C9",
            "winner_team_id": "FLY",
            "blue_picks": ["Rumble", "Zyra", "Cassiopeia", "Kalista", "Renata"],
            "red_picks": ["Jax", "Sejuani", "Ahri", "Jinx", "Nautilus"],
        },
    ],
    # Game 3 starts with Ban1 (6 bans) completed so Blue Pick 1 is immediately active,
    # triggering Pool Depletion Alerts (e.g. Quad mid / Busio sup / Loki mid) right away.
    "current_game_actions": [
        {"phase": "Ban1", "side": "blue", "action_type": "ban", "champion_id": "Hwei"},
        {"phase": "Ban1", "side": "red", "action_type": "ban", "champion_id": "Sylas"},
        {"phase": "Ban1", "side": "blue", "action_type": "ban", "champion_id": "Ivern"},
        {"phase": "Ban1", "side": "red", "action_type": "ban", "champion_id": "Vi"},
        {"phase": "Ban1", "side": "blue", "action_type": "ban", "champion_id": "Bard"},
        {"phase": "Ban1", "side": "red", "action_type": "ban", "champion_id": "Leona"},
    ],
}


def _try_enrich_from_oracles_elixir(scouting: dict[str, dict[str, Any]]) -> bool:
    """If Oracle's Elixir CSVs are placed in data/raw/, compute real team 0-15 metrics."""
    csv_files = sorted(RAW_DIR.glob("*.csv"))
    if not csv_files:
        return False

    try:
        df = pd.concat([pd.read_csv(f, low_memory=False) for f in csv_files], ignore_index=True)
        if "position" not in df.columns or "teamname" not in df.columns:
            return False

        team_rows = df[df["position"] == "team"]
        name_map = {v["team_name"].lower(): k for k, v in scouting.items()}
        updated = False
        for team_name_lower, team_id in name_map.items():
            sub = team_rows[team_rows["teamname"].astype(str).str.lower() == team_name_lower]
            if len(sub) < 5:
                continue
            entry = scouting[team_id]
            entry["sample_games"] = int(len(sub))
            if "golddiffat15" in sub.columns and sub["golddiffat15"].notna().any():
                entry["metrics_0_15"]["gd15"] = int(round(sub["golddiffat15"].dropna().mean()))
            if "firstblood" in sub.columns and sub["firstblood"].notna().any():
                entry["metrics_0_15"]["first_blood_rate"] = round(float(sub["firstblood"].dropna().mean()), 3)
            if "void_grubs" in sub.columns and sub["void_grubs"].notna().any():
                entry["metrics_0_15"]["voidgrubs_rate"] = round(
                    min(1.0, float((sub["void_grubs"].fillna(0) >= 3).mean())), 3
                )
            if "dragons" in sub.columns and sub["dragons"].notna().any():
                entry["metrics_0_15"]["dragons_rate"] = round(
                    min(1.0, float((sub["dragons"].fillna(0) >= 1).mean())), 3
                )
            updated = True
        return updated
    except Exception as exc:
        print(f"[build_dataset] Warning: failed to parse raw CSVs ({exc}); using curated pro dataset.")
        return False


def _validate_champion_ids() -> None:
    if not CHAMPIONS_PATH.exists():
        print("[build_dataset] Note: champions.json not found yet; skipping champion ID cross-check.")
        return
    champions = json.loads(CHAMPIONS_PATH.read_text(encoding="utf-8"))
    valid_ids = {c["id"] for c in champions}

    missing: set[str] = set()
    for p in PLAYERS_DATA:
        for item in p["champion_pool"]:
            if item["champion_id"] not in valid_ids:
                missing.add(item["champion_id"])
    for g in DEMO_SERIES["previous_games"]:
        for cid in g["blue_picks"] + g["red_picks"]:
            if cid not in valid_ids:
                missing.add(cid)
    for a in DEMO_SERIES["current_game_actions"]:
        if a["champion_id"] not in valid_ids:
            missing.add(a["champion_id"])

    if missing:
        raise ValueError(f"Invalid champion IDs not in champions.json: {sorted(missing)}")


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    _validate_champion_ids()

    scouting_copy = json.loads(json.dumps(SCOUTING_DATA))
    used_csv = _try_enrich_from_oracles_elixir(scouting_copy)

    (PROCESSED_DIR / "teams.json").write_text(
        json.dumps(TEAMS_DATA, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (PROCESSED_DIR / "players.json").write_text(
        json.dumps(PLAYERS_DATA, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (PROCESSED_DIR / "scouting.json").write_text(
        json.dumps(scouting_copy, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (PROCESSED_DIR / "demo_series.json").write_text(
        json.dumps(DEMO_SERIES, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    source_note = "Oracle's Elixir CSV + curated pro fallback" if used_csv else "curated pro-esports dataset"
    print(
        f"[build_dataset] Built {len(TEAMS_DATA)} teams, {len(PLAYERS_DATA)} players, "
        f"{len(scouting_copy)} scouting cards, and Instant Demo BO5 ({source_note}) -> {PROCESSED_DIR}"
    )


if __name__ == "__main__":
    main()
