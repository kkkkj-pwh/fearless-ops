"""Pydantic schemas and data contracts for FearlessOps API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["top", "jng", "mid", "bot", "sup"]
DamageType = Literal["AD", "AP", "Mixed"]
Side = Literal["blue", "red"]
ActionType = Literal["ban", "pick"]
DraftPhase = Literal["Ban1", "Pick1", "Ban2", "Pick2"]


class Champion(BaseModel):
    id: str
    name: str
    roles: list[Role]
    tags: list[str]
    damage_type: DamageType
    icon_url: str
    base_win_rate: float


class PlayerChampionEntry(BaseModel):
    champion_id: str
    games: int
    win_rate: float
    mastery_score: float = Field(ge=0.0, le=1.0)


class Player(BaseModel):
    player_id: str
    name: str
    team_id: str
    role: Role
    champion_pool: list[PlayerChampionEntry]


class Team(BaseModel):
    id: str
    name: str
    short_name: str
    region: str
    primary_color: str
    roster: list[str]


class TeamWithRoster(Team):
    players: list[Player]


class LaneResourceTilt(BaseModel):
    top: float
    mid: float
    bot: float


class Metrics0To15(BaseModel):
    voidgrubs_rate: float
    dragons_rate: float
    objective_priority: str
    gd15: int
    first_blood_rate: float
    lane_resource_tilt: LaneResourceTilt


class ScoutingCard(BaseModel):
    team_id: str
    team_name: str
    sample_games: int
    metrics_0_15: Metrics0To15
    counter_takeaways: list[str] = Field(min_length=3, max_length=3)


class DraftAction(BaseModel):
    phase: DraftPhase
    side: Side
    action_type: ActionType
    champion_id: str


class PreviousGame(BaseModel):
    game_number: int = Field(ge=1, le=5)
    blue_team_id: str
    red_team_id: str
    winner_team_id: str | None = None
    blue_picks: list[str] = Field(default_factory=list)
    red_picks: list[str] = Field(default_factory=list)


class DraftSlot(BaseModel):
    step_index: int
    phase: DraftPhase
    side: Side
    action_type: ActionType


class PlayerPoolStatus(BaseModel):
    team_id: str
    side: Side
    player_id: str
    player_name: str
    role: Role
    total_high_mastery: int
    remaining_high_mastery: int
    remaining_champions: list[str]
    unavailable_champions: list[str]
    alert_level: Literal["healthy", "watchlist", "critical"]


class PoolDepletionAlert(BaseModel):
    team_id: str
    side: Side
    player_id: str
    player_name: str
    role: Role
    remaining_high_mastery: int
    remaining_champions: list[str]
    severity: Literal["watchlist", "critical"]
    message: str


class DraftStateRequest(BaseModel):
    blue_team_id: str
    red_team_id: str
    current_game: int = Field(default=1, ge=1, le=5)
    previous_games: list[PreviousGame] = Field(default_factory=list)
    actions: list[DraftAction] = Field(default_factory=list)


class CompSummary(BaseModel):
    has_engage: bool
    has_frontline: bool
    ap_count: int
    ad_count: int
    mixed_count: int
    warnings: list[str]


class DraftEvaluateResponse(BaseModel):
    blue_team_id: str
    red_team_id: str
    current_game: int
    fearless_locked: list[str]
    blue_bans: list[str]
    red_bans: list[str]
    blue_picks: list[str]
    red_picks: list[str]
    completed_steps: int
    total_steps: int
    is_complete: bool
    next_slot: DraftSlot | None
    blue_win_prob: float
    blue_comp: CompSummary
    red_comp: CompSummary
    pool_alerts: list[PoolDepletionAlert]
    pool_radar: list[PlayerPoolStatus]


class RecommendRequest(DraftStateRequest):
    alpha: float = Field(default=0.6, ge=0.0, le=1.0)
    top_k: int = Field(default=5, ge=1, le=20)
    role_filter: Role | None = None


class RecommendationItem(BaseModel):
    champion_id: str
    champion_name: str
    icon_url: str
    roles: list[Role]
    damage_type: DamageType
    current_win_delta: float
    fearless_tax: float
    composite_score: float
    reason_tags: list[str] = Field(min_length=2, max_length=3)


class RecommendResponse(BaseModel):
    acting_side: Side
    acting_team_id: str
    action_type: ActionType
    phase: DraftPhase
    alpha: float
    recommendations: list[RecommendationItem]


class BriefExportRequest(DraftStateRequest):
    alpha: float = Field(default=0.6, ge=0.0, le=1.0)


class BriefExportResponse(BaseModel):
    title: str
    markdown: str
    summary: dict


class FeatureWeight(BaseModel):
    feature: str
    weight: float
    importance_pct: float
    description: str


class TransparencyResponse(BaseModel):
    data_source: str
    patch_version: str
    champions_count: int
    teams_count: int
    players_count: int
    total_scouting_games: int
    last_imported_match: str | None = None
    model_name: str
    model_description: str
    feature_weights: list[FeatureWeight]
    fearless_tax_formula: str
    fearless_tax_notes: list[str]


class GridMatchImportRequest(BaseModel):
    match_id: str = Field(default="grid-lta-2026-w7-g1")
    team_id: str
    opponent_team_id: str = Field(default="C9")
    gd15: int
    first_blood: bool
    voidgrubs_secured: int = Field(ge=0, le=6)
    dragons_secured: int = Field(ge=0, le=4)
    lane_resource_tilt: LaneResourceTilt
    note: str | None = None


class GridMatchImportResponse(BaseModel):
    status: Literal["imported"]
    match_id: str
    team_id: str
    updated_scouting: ScoutingCard


class InstantDemoResponse(BaseModel):
    series_id: str
    title: str
    best_of: int
    score: dict[str, int]
    blue_team: TeamWithRoster
    red_team: TeamWithRoster
    blue_scouting: ScoutingCard
    red_scouting: ScoutingCard
    previous_games: list[PreviousGame]
    current_game_actions: list[DraftAction]
    draft_state: DraftEvaluateResponse
    recommendations: RecommendResponse
