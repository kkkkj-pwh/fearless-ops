/** Strict TypeScript API contracts mirrored from backend/app/schemas.py (v2.0 Real GRID Data) */

export type Role = 'top' | 'jng' | 'mid' | 'bot' | 'sup';
export type DamageType = 'AD' | 'AP' | 'Mixed';
export type Side = 'blue' | 'red';
export type ActionType = 'ban' | 'pick';
export type DraftPhase = 'Ban1' | 'Pick1' | 'Ban2' | 'Pick2';

export interface Champion {
  id: string;
  name: string;
  roles: Role[];
  tags: string[];
  damage_type: DamageType;
  icon_url: string;
  base_win_rate: number;
}

export interface PlayerChampionEntry {
  champion_id: string;
  games: number;
  win_rate: number;
  mastery_score: number;
}

export interface Player {
  player_id: string;
  grid_player_id?: string | null;
  name: string;
  team_id: string;
  role: Role;
  champion_pool: PlayerChampionEntry[];
}

export interface TeamWithRoster {
  id: string;
  grid_team_id?: string | null;
  name: string;
  short_name: string;
  region: string;
  primary_color: string;
  sample_games?: number;
  sample_series?: number;
  roster: string[];
  players: Player[];
}

export interface LaneResourceTilt {
  top: number;
  mid: number;
  bot: number;
}

export interface Metrics0To15 {
  voidgrubs_rate: number;
  dragons_rate: number;
  objective_priority: string;
  gd15: number;
  first_blood_rate: number;
  lane_resource_tilt: LaneResourceTilt;
}

export interface MetricCoverage {
  gd15_games: number;
  first_blood_games: number;
  voidgrub_games: number;
  first_dragon_games: number;
  turret_plate_games: number;
}

export interface TendencyChampion {
  champion_id: string;
  champion_name: string;
  count: number;
  rate: number;
}

export interface SideTendencies {
  blue_games: number;
  blue_win_rate: number;
  red_games: number;
  red_win_rate: number;
  blue_first_picks: TendencyChampion[];
  red_first_bans: TendencyChampion[];
}

export interface ScoutingCard {
  team_id: string;
  grid_team_id?: string | null;
  team_name: string;
  sample_games: number;
  sample_series?: number;
  metrics_0_15: Metrics0To15;
  metric_coverage?: MetricCoverage | null;
  side_tendencies?: SideTendencies | null;
  evidence_series_ids?: string[];
  counter_takeaways: string[];
}

export interface DraftAction {
  phase: DraftPhase;
  side: Side;
  action_type: ActionType;
  champion_id: string;
}

export interface PreviousGame {
  game_number: number;
  blue_team_id: string;
  red_team_id: string;
  winner_team_id?: string | null;
  blue_picks: string[];
  red_picks: string[];
}

export interface DraftSlot {
  step_index: number;
  phase: DraftPhase;
  side: Side;
  action_type: ActionType;
}

export interface CompSummary {
  has_engage: boolean;
  has_frontline: boolean;
  ap_count: number;
  ad_count: number;
  mixed_count: number;
  warnings: string[];
}

export interface WinProbCI {
  blue_low: number;
  blue_high: number;
  margin_of_error: number;
}

export interface AttributionDriver {
  key: string;
  label: string;
  delta_pct: number;
  side: 'blue' | 'red' | 'even';
  detail: string;
}

export interface DraftVerdict {
  grade: 'S' | 'A' | 'B' | 'C';
  coached_side: Side;
  coached_team_id: string;
  final_win_prob: number;
  margin_of_error: number;
  top_drivers: AttributionDriver[];
  win_condition: string;
  key_advantage: string;
}

export interface AblationTier {
  tier: string;
  features: string;
  roc_auc: number;
  brier_score: number;
  log_loss: number;
  accuracy: number;
  auc_vs_baseline: number;
}

export interface ObjectiveEdge {
  blue_pct: number;
  red_pct: number;
  favored_side: 'blue' | 'red' | 'even';
  summary: string;
}

export interface LanePrioItem {
  lane: 'TOP' | 'MID' | 'BOT';
  favored_side: 'blue' | 'red' | 'even';
  edge_score: number;
  label: string;
}

export interface LiveMapScript {
  lane_prio: LanePrioItem[];
  voidgrub_edge: ObjectiveEdge;
  first_dragon_edge: ObjectiveEdge;
  jungle_call: string;
}

export interface PlayerPoolStatus {
  team_id: string;
  side: Side;
  player_id: string;
  player_name: string;
  role: Role;
  total_high_mastery: number;
  remaining_high_mastery: number;
  remaining_champions: string[];
  unavailable_champions: string[];
  alert_level: 'healthy' | 'watchlist' | 'critical';
}

export interface PoolDepletionAlert {
  team_id: string;
  side: Side;
  player_id: string;
  player_name: string;
  role: Role;
  remaining_high_mastery: number;
  remaining_champions: string[];
  severity: 'watchlist' | 'critical';
  message: string;
}

export interface CheckmatePinchOpportunity {
  team_id: string;
  player_id: string;
  player_name: string;
  role: Role;
  remaining_comfort_count: number;
  remaining_champions: string[];
  severity: 'CHECKMATE' | 'PINCH_READY' | 'SAFE';
  recommended_sequence: string;
  projected_opponent_wr_drop: number;
}

export interface DraftStateRequest {
  blue_team_id: string;
  red_team_id: string;
  coached_side: Side;
  current_game: number;
  previous_games: PreviousGame[];
  actions: DraftAction[];
}

export interface DraftEvaluateResponse {
  blue_team_id: string;
  red_team_id: string;
  coached_side: Side;
  opponent_team_id: string;
  current_game: number;
  fearless_locked: string[];
  blue_bans: string[];
  red_bans: string[];
  blue_picks: string[];
  red_picks: string[];
  completed_steps: number;
  total_steps: number;
  is_complete: boolean;
  next_slot: DraftSlot | null;
  blue_win_prob: number;
  pure_draft_blue_win_prob: number;
  win_prob_ci: WinProbCI;
  win_prob_attribution: AttributionDriver[];
  blue_comp: CompSummary;
  red_comp: CompSummary;
  map_script: LiveMapScript;
  draft_verdict?: DraftVerdict | null;
  pool_alerts: PoolDepletionAlert[];
  pool_radar: PlayerPoolStatus[];
  checkmate_pinches?: CheckmatePinchOpportunity[];
  next_game_cliff?: string[];
}

export interface RecommendRequest extends DraftStateRequest {
  alpha: number;
  top_k: number;
  role_filter?: Role | null;
}

export interface RecommendationItem {
  champion_id: string;
  champion_name: string;
  icon_url: string;
  roles: Role[];
  damage_type: DamageType;
  current_win_delta: number;
  fearless_tax: number;
  composite_score: number;
  reason_tags: string[];
}

export interface RecommendResponse {
  acting_side: Side;
  acting_team_id: string;
  action_type: ActionType;
  phase: DraftPhase;
  alpha: number;
  recommendations: RecommendationItem[];
}

export interface BriefExportRequest extends DraftStateRequest {
  alpha: number;
}

export interface BriefExportResponse {
  title: string;
  markdown: string;
  summary: {
    blue_team_id: string;
    red_team_id: string;
    current_game: number;
    fearless_locked_count: number;
    alert_count: number;
    top_recommendations: string[];
  };
}

export interface FeatureWeight {
  feature: string;
  weight: number;
  importance_pct: number;
  description: string;
}

export interface ModelMetricBlock {
  roc_auc: number;
  brier_score: number;
  log_loss: number;
  accuracy: number;
}

export interface TransparencyResponse {
  data_source: string;
  patch_version: string;
  champions_count: number;
  teams_count: number;
  players_count: number;
  total_scouting_games: number;
  total_grid_series: number;
  total_grid_games: number;
  last_imported_match: string | null;
  model_name: string;
  model_description: string;
  split_strategy: string;
  train_games: number;
  test_games: number;
  bootstrap_samples?: number;
  methodology_note?: string;
  holdout_metrics: Record<string, number>;
  ablation_tiers?: AblationTier[];
  ablation: {
    baseline_meta_plus_side?: ModelMetricBlock;
    full_model_with_mastery_comp_fearless?: ModelMetricBlock;
    roc_auc_delta?: number;
    brier_delta?: number;
    log_loss_delta?: number;
  };
  model_comparison_holdout: Record<string, ModelMetricBlock>;
  feature_weights: FeatureWeight[];
  fearless_tax_formula: string;
  fearless_tax_notes: string[];
}

export interface GridMatchImportRequest {
  match_id: string;
  team_id: string;
  opponent_team_id: string;
  gd15: number;
  first_blood: boolean;
  voidgrubs_secured: number;
  dragons_secured: number;
  lane_resource_tilt: LaneResourceTilt;
  note?: string;
}

export interface GridMatchImportResponse {
  status: 'imported';
  match_id: string;
  team_id: string;
  updated_scouting: ScoutingCard;
}

export interface ActualProPick {
  step_index: number;
  phase: DraftPhase;
  side: Side;
  action_type: ActionType;
  team_id: string;
  champion_id: string;
  champion_name: string;
  game_winner_team_id: string;
  actual_outcome: 'WIN' | 'LOSS';
}

export interface RealBO5Scenario {
  scenario_id: string;
  series_id: string;
  title: string;
  event: string;
  stage: string;
  date: string;
  best_of: number;
  blue_team_id: string;
  red_team_id: string;
  current_game: number;
  score: Record<string, number>;
  fearless_locked_count: number;
  previous_games: PreviousGame[];
  current_game_actions: DraftAction[];
  actual_pro_pick: ActualProPick;
  is_default: boolean;
}

export interface AuditProPickResponse {
  scenario_id: string;
  series_id: string;
  event: string;
  acting_team_id: string;
  acting_side: Side;
  actual_pick: string;
  actual_pick_name: string;
  actual_outcome: 'WIN' | 'LOSS';
  game_winner_team_id: string;
  recommended_pick: string;
  recommended_pick_name: string;
  actual_win_delta: number;
  recommended_win_delta: number;
  win_prob_delta: number;
  actual_fearless_tax: number;
  recommended_fearless_tax: number;
  fearless_tax_delta: number;
  matched_top_pick: boolean;
  verdict: string;
}

export interface GhostAlternative {
  champion_id: string;
  champion_name: string;
  style_score: number;
  note: string;
}

export interface GhostMoveRequest extends DraftStateRequest {
  apply: boolean;
  alpha: number;
}

export interface GhostMoveResponse {
  champion_id: string;
  champion_name: string;
  action_type: 'BAN' | 'PICK';
  side: 'BLUE' | 'RED';
  acting_team: string;
  style_score: number;
  tactical_rationale: string;
  alternatives: GhostAlternative[];
  applied: boolean;
  updated_actions: DraftAction[];
  draft_state: DraftEvaluateResponse;
  recommendations: RecommendResponse | null;
}

export interface InstantDemoResponse {
  series_id: string;
  scenario_id?: string | null;
  title: string;
  event?: string | null;
  date?: string | null;
  best_of: number;
  score: Record<string, number>;
  blue_team: TeamWithRoster;
  red_team: TeamWithRoster;
  blue_scouting: ScoutingCard;
  red_scouting: ScoutingCard;
  previous_games: PreviousGame[];
  current_game_actions: DraftAction[];
  actual_pro_pick?: ActualProPick | null;
  draft_state: DraftEvaluateResponse;
  recommendations: RecommendResponse;
}
