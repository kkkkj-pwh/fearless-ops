import type {
  AuditProPickResponse,
  BriefExportRequest,
  BriefExportResponse,
  Champion,
  DraftEvaluateResponse,
  DraftStateRequest,
  DraftVerdict,
  GhostMoveRequest,
  GhostMoveResponse,
  GridMatchImportRequest,
  GridMatchImportResponse,
  InstantDemoResponse,
  RealBO5Scenario,
  RecommendRequest,
  RecommendResponse,
  ScoutingCard,
  Side,
  TeamWithRoster,
  TransparencyResponse,
} from '../types/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getInstantDemo: (scenarioId?: string) =>
    request<InstantDemoResponse>(
      scenarioId ? `/api/demo/instant?scenario_id=${encodeURIComponent(scenarioId)}` : '/api/demo/instant'
    ),
  postInstantDemo: (body: { scenario_id?: string; team_id?: string }) =>
    request<InstantDemoResponse>('/api/demo/instant', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getScenarios: () => request<RealBO5Scenario[]>('/api/scenarios'),
  getChampions: () => request<Champion[]>('/api/champions'),
  getTeams: () => request<TeamWithRoster[]>('/api/teams'),
  getScouting: (teamId: string) => request<ScoutingCard>(`/api/scouting/${encodeURIComponent(teamId)}`),
  evaluateDraft: (body: DraftStateRequest) =>
    request<DraftEvaluateResponse>('/api/draft/evaluate', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  recommendDraft: (body: RecommendRequest) =>
    request<RecommendResponse>('/api/draft/recommend', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  ghostMove: (body: GhostMoveRequest) =>
    request<GhostMoveResponse>('/api/draft/ghost-move', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getDraftVerdict: (body: DraftStateRequest & { coached_side: Side }) =>
    request<DraftVerdict>('/api/draft/verdict', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  auditProPick: (scenarioId: string | null, alpha: number) =>
    request<AuditProPickResponse>('/api/draft/audit-pro-pick', {
      method: 'POST',
      body: JSON.stringify({ scenario_id: scenarioId, alpha }),
    }),
  exportBrief: (body: BriefExportRequest) =>
    request<BriefExportResponse>('/api/brief/export', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getTransparency: () => request<TransparencyResponse>('/api/model/transparency'),
  importGridMatch: (body: GridMatchImportRequest) =>
    request<GridMatchImportResponse>('/api/data/import-match', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
};
