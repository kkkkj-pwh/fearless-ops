"""Pydantic schemas and data contracts for FearlessOps API (v2.0 Real GRID Data)."""

from __future__ import annotations

from typing import Any, Literal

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
    grid_player_id: str | None = None
    name: str
    team_id: str
    role: Role
    champion_pool: list[PlayerChampionEntry]


class Team(BaseModel):
    id: str
    grid_team_id: str | None = None
    name: str
    short_name: str
    region: str
    primary_color: str
    sample_games: int = 0
    sample_series: int = 0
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


class MetricCoverage(BaseModel):
    gd15_games: int = 0
    first_blood_games: int = 0
    voidgrub_games: int = 0
    first_dragon_games: int = 0
    turret_plate_games: int = 0


class TendencyChampion(BaseModel):
    champion_id: str
    champion_name: str
    count: int
    rate: float


class SideTendencies(BaseModel):
    blue_games: int
    blue_win_rate: float
    red_games: int
    red_win_rate: float
    blue_first_picks: list[TendencyChampion] = Field(default_factory=list)
    red_first_bans: list[TendencyChampion] = Field(default_factory=list)


class ScoutingCard(BaseModel):
    team_id: str
    grid_team_id: str | None = None
    team_name: str
    sample_games: int
    sample_series: int = 0
    metrics_0_15: Metrics0To15
    metric_coverage: MetricCoverage | None = None
    side_tendencies: SideTendencies | None = None
    evidence_series_ids: list[str] = Field(default_factory=list)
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


class CheckmatePinchOpportunity(BaseModel):
    team_id: str
    player_id: str
    player_name: str
    role: Role
    remaining_comfort_count: int = Field(ge=0)
    remaining_champions: list[str]
    severity: Literal["CHECKMATE", "PINCH_READY", "SAFE"]
    recommended_sequence: str
    projected_opponent_wr_drop: float = Field(ge=0.0, le=100.0)


class DraftStateRequest(BaseModel):
    blue_team_id: str
    red_team_id: str
    coached_side: Side | None = None
    current_game: int = Field(default=1, ge=1, le=5)
    previous_games: list[PreviousGame] = Field(default_factory=list)
    actions: list[DraftAction] = Field(default_factory=list)
    include_elo: bool = True


class CompSummary(BaseModel):
    has_engage: bool
    has_frontline: bool
    ap_count: int
    ad_count: int
    mixed_count: int
    warnings: list[str]


class WinProbCI(BaseModel):
    blue_low: float
    blue_high: float
    margin_of_error: float


class AttributionDriver(BaseModel):
    key: str
    label: str
    delta_pct: float
    side: Literal["blue", "red", "even"]
    detail: str


class DraftVerdict(BaseModel):
    grade: Literal["S", "A", "B", "C"]
    coached_side: Side
    coached_team_id: str
    final_win_prob: float
    margin_of_error: float
    top_drivers: list[AttributionDriver]
    win_condition: str
    key_advantage: str


class ObjectiveEdge(BaseModel):
    blue_pct: int
    red_pct: int
    favored_side: Literal["blue", "red", "even"]
    summary: str


class LanePrioItem(BaseModel):
    lane: Literal["TOP", "MID", "BOT"]
    favored_side: Literal["blue", "red", "even"]
    edge_score: float
    label: str


class LiveMapScript(BaseModel):
    lane_prio: list[LanePrioItem]
    voidgrub_edge: ObjectiveEdge
    first_dragon_edge: ObjectiveEdge
    jungle_call: str


class DraftEvaluateResponse(BaseModel):
    blue_team_id: str
    red_team_id: str
    coached_side: Side
    opponent_team_id: str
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
    pure_draft_blue_win_prob: float
    win_prob_ci: WinProbCI
    win_prob_attribution: list[AttributionDriver]
    blue_comp: CompSummary
    red_comp: CompSummary
    map_script: LiveMapScript
    draft_verdict: DraftVerdict | None = None
    pool_alerts: list[PoolDepletionAlert]
    pool_radar: list[PlayerPoolStatus]
    checkmate_pinches: list[CheckmatePinchOpportunity] = Field(default_factory=list)
    next_game_cliff: list[str] = Field(default_factory=list)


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
    summary: dict[str, Any]


class FeatureWeight(BaseModel):
    feature: str
    weight: float
    importance_pct: float
    description: str


class AblationTier(BaseModel):
    tier: str
    features: str
    roc_auc: float
    brier_score: float
    log_loss: float
    accuracy: float
    auc_vs_baseline: float


class TransparencyResponse(BaseModel):
    data_source: str
    patch_version: str
    champions_count: int
    teams_count: int
    players_count: int
    total_scouting_games: int
    total_grid_series: int = 0
    total_grid_games: int = 0
    last_imported_match: str | None = None
    model_name: str
    model_description: str
    split_strategy: str = "Chronological 80/20 Series Split"
    train_games: int = 0
    test_games: int = 0
    bootstrap_samples: int = 100
    methodology_note: str = ""
    holdout_metrics: dict[str, float] = Field(default_factory=dict)
    ablation_tiers: list[AblationTier] = Field(default_factory=list)
    ablation: dict[str, Any] = Field(default_factory=dict)
    model_comparison_holdout: dict[str, Any] = Field(default_factory=dict)
    feature_weights: list[FeatureWeight]
    fearless_tax_formula: str
    fearless_tax_notes: list[str]


class GridMatchImportRequest(BaseModel):
    match_id: str = Field(default="GRID-LTA-2026-W8-DEMO")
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


class ActualProPick(BaseModel):
    step_index: int
    phase: DraftPhase
    side: Side
    action_type: ActionType
    team_id: str
    champion_id: str
    champion_name: str
    game_winner_team_id: str
    actual_outcome: Literal["WIN", "LOSS"]


class RealBO5Scenario(BaseModel):
    scenario_id: str
    series_id: str
    title: str
    event: str
    stage: str
    date: str
    best_of: int
    blue_team_id: str
    red_team_id: str
    current_game: int
    score: dict[str, int]
    fearless_locked_count: int
    previous_games: list[PreviousGame]
    current_game_actions: list[DraftAction]
    actual_pro_pick: ActualProPick
    is_default: bool = False


class InstantDemoRequest(BaseModel):
    scenario_id: str | None = None
    team_id: str | None = None


class AuditProPickRequest(BaseModel):
    scenario_id: str | None = None
    alpha: float = Field(default=0.6, ge=0.0, le=1.0)


class AuditProPickResponse(BaseModel):
    scenario_id: str
    series_id: str
    event: str
    acting_team_id: str
    acting_side: Side
    actual_pick: str
    actual_pick_name: str
    actual_outcome: Literal["WIN", "LOSS"]
    game_winner_team_id: str
    recommended_pick: str
    recommended_pick_name: str
    actual_win_delta: float
    recommended_win_delta: float
    win_prob_delta: float
    actual_fearless_tax: float
    recommended_fearless_tax: float
    fearless_tax_delta: float
    matched_top_pick: bool
    verdict: str


class GhostAlternative(BaseModel):
    champion_id: str
    champion_name: str
    style_score: int = Field(ge=0, le=100)
    note: str


class GhostMoveRequest(DraftStateRequest):
    apply: bool = True
    alpha: float = Field(default=0.6, ge=0.0, le=1.0)


class GhostMoveResponse(BaseModel):
    champion_id: str
    champion_name: str
    action_type: Literal["BAN", "PICK"]
    side: Literal["BLUE", "RED"]
    acting_team: str
    style_score: int = Field(ge=0, le=100)
    tactical_rationale: str
    alternatives: list[GhostAlternative] = Field(min_length=1, max_length=2)
    applied: bool
    updated_actions: list[DraftAction]
    draft_state: DraftEvaluateResponse
    recommendations: RecommendResponse | None = None


class InstantDemoResponse(BaseModel):
    series_id: str
    scenario_id: str | None = None
    title: str
    event: str | None = None
    date: str | None = None
    best_of: int
    score: dict[str, int]
    blue_team: TeamWithRoster
    red_team: TeamWithRoster
    blue_scouting: ScoutingCard
    red_scouting: ScoutingCard
    previous_games: list[PreviousGame]
    current_game_actions: list[DraftAction]
    actual_pro_pick: ActualProPick | None = None
    draft_state: DraftEvaluateResponse
    recommendations: RecommendResponse
