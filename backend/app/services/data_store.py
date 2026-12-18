"""In-memory data loader for processed FearlessOps JSON artifacts (v2.0 Real GRID Data)."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.schemas import (
    Champion,
    GridMatchImportRequest,
    LaneResourceTilt,
    Metrics0To15,
    Player,
    RealBO5Scenario,
    ScoutingCard,
    Team,
    TeamWithRoster,
)

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"


class DataStore:
    def __init__(self, data_dir: Path = PROCESSED_DIR) -> None:
        self.data_dir = data_dir
        self.champions: dict[str, Champion] = {}
        self.champion_macro: dict[str, dict[str, Any]] = {}
        self.teams: dict[str, Team] = {}
        self.players: dict[str, Player] = {}
        self.players_by_team: dict[str, list[Player]] = {}
        self.scouting: dict[str, ScoutingCard] = {}
        self._base_scouting: dict[str, ScoutingCard] = {}
        self._imported_matches: dict[str, dict[str, GridMatchImportRequest]] = {}
        self.scenarios: list[RealBO5Scenario] = []
        self.scenarios_by_id: dict[str, RealBO5Scenario] = {}
        self.demo_series: dict[str, Any] = {}
        self.grid_summary: dict[str, Any] = {}
        self.patch_version: str = "latest"
        self.data_source: str = "Official GRID LoL Pro Event Feeds (2025-2026)"
        self._base_data_source: str = "Official GRID LoL Pro Event Feeds (2025-2026)"
        self.last_imported_match: str | None = None
        self.reload()

    def reload(self) -> None:
        champs_raw = json.loads((self.data_dir / "champions.json").read_text(encoding="utf-8"))
        self.champions = {c["id"]: Champion.model_validate(c) for c in champs_raw}

        if champs_raw:
            match = re.search(r"/cdn/([^/]+)/img/", champs_raw[0].get("icon_url", ""))
            if match:
                self.patch_version = match.group(1)

        macro_path = self.data_dir / "champion_macro_profiles.json"
        if macro_path.exists():
            self.champion_macro = json.loads(macro_path.read_text(encoding="utf-8"))
        else:
            self.champion_macro = {}

        summary_path = self.data_dir / "grid_ingestion_summary.json"
        if summary_path.exists():
            self.grid_summary = json.loads(summary_path.read_text(encoding="utf-8"))
            self._base_data_source = self.grid_summary.get("source", self._base_data_source)
        else:
            self.grid_summary = {}
        self.data_source = self._base_data_source

        teams_raw = json.loads((self.data_dir / "teams.json").read_text(encoding="utf-8"))
        self.teams = {t["id"]: Team.model_validate(t) for t in teams_raw}

        players_raw = json.loads((self.data_dir / "players.json").read_text(encoding="utf-8"))
        self.players = {p["player_id"]: Player.model_validate(p) for p in players_raw}
        self.players_by_team = {}
        for player in self.players.values():
            self.players_by_team.setdefault(player.team_id, []).append(player)

        scout_path = self.data_dir / "teams_scouting.json"
        if not scout_path.exists():
            scout_path = self.data_dir / "scouting.json"
        scouting_raw = json.loads(scout_path.read_text(encoding="utf-8"))
        self._base_scouting = {k: ScoutingCard.model_validate(v) for k, v in scouting_raw.items()}
        self._imported_matches = {}
        self.last_imported_match = None
        self.scouting = {k: v.model_copy(deep=True) for k, v in self._base_scouting.items()}

        scen_path = self.data_dir / "real_bo5_scenarios.json"
        if scen_path.exists():
            scen_raw = json.loads(scen_path.read_text(encoding="utf-8"))
            self.scenarios = [RealBO5Scenario.model_validate(s) for s in scen_raw]
            self.scenarios_by_id = {s.scenario_id: s for s in self.scenarios}
        else:
            self.scenarios = []
            self.scenarios_by_id = {}

        self.demo_series = json.loads((self.data_dir / "demo_series.json").read_text(encoding="utf-8"))

    def reset_imports(self) -> None:
        """Clear all in-memory GRID imports and restore clean baseline scouting state."""
        self._imported_matches = {}
        self.last_imported_match = None
        self.data_source = self._base_data_source
        self.scouting = {k: v.model_copy(deep=True) for k, v in self._base_scouting.items()}

    def import_grid_match(self, req: GridMatchImportRequest) -> ScoutingCard:
        """Idempotently ingest a GRID-style match telemetry summary in memory (never mutates disk)."""
        key = req.team_id.upper()
        if key not in self._base_scouting:
            raise KeyError(f"Unknown team_id: {req.team_id}")

        team_imports = self._imported_matches.setdefault(key, {})
        team_imports[req.match_id] = req

        base_card = self._base_scouting[key]
        base_n = base_card.sample_games
        base_m = base_card.metrics_0_15
        imports = list(team_imports.values())
        total_n = base_n + len(imports)

        sum_gd15 = base_m.gd15 * base_n + sum(r.gd15 for r in imports)
        sum_fb = base_m.first_blood_rate * base_n + sum(1.0 if r.first_blood else 0.0 for r in imports)
        sum_grub = base_m.voidgrubs_rate * base_n + sum(1.0 if r.voidgrubs_secured >= 3 else 0.0 for r in imports)
        sum_drag = base_m.dragons_rate * base_n + sum(1.0 if r.dragons_secured >= 1 else 0.0 for r in imports)
        sum_top = base_m.lane_resource_tilt.top * base_n + sum(r.lane_resource_tilt.top for r in imports)
        sum_mid = base_m.lane_resource_tilt.mid * base_n + sum(r.lane_resource_tilt.mid for r in imports)

        new_gd15 = int(round(sum_gd15 / total_n))
        new_fb = round(sum_fb / total_n, 3)
        new_grub = round(sum_grub / total_n, 3)
        new_drag = round(sum_drag / total_n, 3)
        tilt_top = round(sum_top / total_n, 2)
        tilt_mid = round(sum_mid / total_n, 2)
        tilt_bot = round(max(0.0, 1.0 - tilt_top - tilt_mid), 2)

        priority = "Voidgrubs-Heavy" if new_grub - new_drag >= 0.08 else (
            "Dragon-Focused" if new_drag - new_grub >= 0.08 else "Balanced-Objective"
        )

        grub_unit = "Voidgrub" if req.voidgrubs_secured == 1 else "Voidgrubs"
        drag_unit = "Dragon" if req.dragons_secured == 1 else "Dragons"
        custom_note = (
            req.note
            or f"GRID Match {req.match_id} vs {req.opponent_team_id}: {base_card.team_id} posted "
            f"{'+' if req.gd15 >= 0 else ''}{req.gd15} GD@15, {req.voidgrubs_secured} {grub_unit}, "
            f"and {req.dragons_secured} {drag_unit}; scouting baseline recalibrated (n={total_n})."
        )
        updated_takeaways = [custom_note, base_card.counter_takeaways[0], base_card.counter_takeaways[1]]

        updated = ScoutingCard(
            team_id=base_card.team_id,
            grid_team_id=base_card.grid_team_id,
            team_name=base_card.team_name,
            sample_games=total_n,
            sample_series=base_card.sample_series + len(imports),
            metrics_0_15=Metrics0To15(
                voidgrubs_rate=new_grub,
                dragons_rate=new_drag,
                objective_priority=priority,
                gd15=new_gd15,
                first_blood_rate=new_fb,
                lane_resource_tilt=LaneResourceTilt(top=tilt_top, mid=tilt_mid, bot=tilt_bot),
            ),
            metric_coverage=base_card.metric_coverage,
            side_tendencies=base_card.side_tendencies,
            evidence_series_ids=base_card.evidence_series_ids,
            counter_takeaways=updated_takeaways,
        )
        self.scouting[key] = updated
        self.last_imported_match = req.match_id
        self.data_source = f"{self._base_data_source} + Live Import ({req.match_id})"
        return updated

    def get_team_with_roster(self, team_id: str) -> TeamWithRoster:
        if team_id not in self.teams:
            raise KeyError(f"Unknown team_id: {team_id}")
        team = self.teams[team_id]
        roster_players = [self.players[pid] for pid in team.roster if pid in self.players]
        return TeamWithRoster(**team.model_dump(), players=roster_players)


@lru_cache(maxsize=1)
def get_data_store() -> DataStore:
    return DataStore()
