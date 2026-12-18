import type {
  BriefExportRequest,
  BriefExportResponse,
  Champion,
  DraftEvaluateResponse,
  DraftStateRequest,
  GridMatchImportRequest,
  GridMatchImportResponse,
  InstantDemoResponse,
  RecommendRequest,
  RecommendResponse,
  ScoutingCard,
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
  getInstantDemo: () => request<InstantDemoResponse>('/api/demo/instant'),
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
  exportBrief: (body: BriefExportRequest) =>
    request<BriefExportResponse>('/api/brief/export', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getTransparency: () => request<TransparencyResponse>('/api/meta/transparency'),
  importGridMatch: (body: GridMatchImportRequest) =>
    request<GridMatchImportResponse>('/api/data/import-match', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
};
