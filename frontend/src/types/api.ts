/** Strict TypeScript API contracts mirrored from backend/app/schemas.py */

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
  name: string;
  team_id: string;
  role: Role;
  champion_pool: PlayerChampionEntry[];
}

export interface TeamWithRoster {
  id: string;
  name: string;
  short_name: string;
  region: string;
  primary_color: string;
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

export interface ScoutingCard {
  team_id: string;
  team_name: string;
  sample_games: number;
  metrics_0_15: Metrics0To15;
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

export interface DraftStateRequest {
  blue_team_id: string;
  red_team_id: string;
  current_game: number;
  previous_games: PreviousGame[];
  actions: DraftAction[];
}

export interface DraftEvaluateResponse {
  blue_team_id: string;
  red_team_id: string;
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
  blue_comp: CompSummary;
  red_comp: CompSummary;
  pool_alerts: PoolDepletionAlert[];
  pool_radar: PlayerPoolStatus[];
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

export interface TransparencyResponse {
  data_source: string;
  patch_version: string;
  champions_count: number;
  teams_count: number;
  players_count: number;
  total_scouting_games: number;
  last_imported_match: string | null;
  model_name: string;
  model_description: string;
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

export interface InstantDemoResponse {
  series_id: string;
  title: string;
  best_of: number;
  score: Record<string, number>;
  blue_team: TeamWithRoster;
  red_team: TeamWithRoster;
  blue_scouting: ScoutingCard;
  red_scouting: ScoutingCard;
  previous_games: PreviousGame[];
  current_game_actions: DraftAction[];
  draft_state: DraftEvaluateResponse;
  recommendations: RecommendResponse;
}
