import React, { useMemo, useState } from 'react';
import { AlertTriangle, Crosshair, Flame, SlidersHorizontal, Sparkles } from 'lucide-react';
import type { Champion, CheckmatePinchOpportunity, DraftEvaluateResponse, RecommendResponse } from '../types/api';
import { ChampionAvatar } from './ChampionAvatar';

interface RightIntelPanelProps {
  championMap: Record<string, Champion>;
  draftState: DraftEvaluateResponse | null;
  recommendations: RecommendResponse | null;
  alpha: number;
  onChangeAlpha: (val: number) => void;
  onExecuteRecommendation: (championId: string) => void;
  isRecommending: boolean;
}

const SEVERITY_RANK: Record<'critical' | 'watchlist' | 'healthy', number> = {
  critical: 0,
  watchlist: 1,
  healthy: 2,
};

export const RightIntelPanel: React.FC<RightIntelPanelProps> = ({
  championMap,
  draftState,
  recommendations,
  alpha,
  onChangeAlpha,
  onExecuteRecommendation,
  isRecommending,
}) => {
  const [radarTab, setRadarTab] = useState<'all' | 'blue' | 'red'>('all');
  const [expandedPinchId, setExpandedPinchId] = useState<string | null>(null);

  const pinchByPlayerId = useMemo(() => {
    const map: Record<string, CheckmatePinchOpportunity> = {};
    for (const p of draftState?.checkmate_pinches ?? []) {
      map[p.player_id] = p;
    }
    return map;
  }, [draftState]);

  const radarPlayers = useMemo(() => {
    if (!draftState) return [];
    const pinchRank = (pid: string): number => {
      const sev = pinchByPlayerId[pid]?.severity;
      if (sev === 'CHECKMATE') return 0;
      if (sev === 'PINCH_READY') return 1;
      return 2;
    };
    return draftState.pool_radar
      .filter((p) => (radarTab === 'all' ? true : p.side === radarTab))
      .slice()
      .sort((a, b) => {
        const pDiff = pinchRank(a.player_id) - pinchRank(b.player_id);
        if (pDiff !== 0) return pDiff;
        const diff = SEVERITY_RANK[a.alert_level] - SEVERITY_RANK[b.alert_level];
        if (diff !== 0) return diff;
        if (a.remaining_high_mastery !== b.remaining_high_mastery) {
          return a.remaining_high_mastery - b.remaining_high_mastery;
        }
        return a.side === 'red' && b.side === 'blue' ? -1 : 0;
      });
  }, [draftState, radarTab, pinchByPlayerId]);

  if (!draftState) {
    return (
      <aside className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex items-center justify-center text-xs text-slate-400">
        Loading pool radar &amp; recommender...
      </aside>
    );
  }

  const criticalCount = draftState.pool_alerts.filter((a) => a.severity === 'critical').length;
  const watchlistCount = draftState.pool_alerts.filter((a) => a.severity === 'watchlist').length;
  const winWeightPct = Math.round(alpha * 100);
  const taxWeightPct = 100 - winWeightPct;
  const actionVerb = recommendations?.action_type === 'ban' ? 'Ban' : 'Pick';

  return (
    <aside className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex flex-col gap-3 overflow-y-auto h-full">
      {/* 1. Champion Pool Depletion Radar (CRITICAL pinned to top) */}
      <section className="flex flex-col gap-2">
        <div className="flex items-center justify-between gap-1.5 flex-wrap">
          <div className="flex items-center gap-1.5">
            <AlertTriangle
              className={`w-3.5 h-3.5 ${
                criticalCount > 0 ? 'text-red-400' : watchlistCount > 0 ? 'text-amber-400' : 'text-emerald-400'
              }`}
            />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">
              Pool Depletion Radar
            </h2>
          </div>
          <div className="flex items-center gap-1 tabular-nums">
            {criticalCount > 0 && (
              <span className="text-[9.5px] font-extrabold px-1.5 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/40">
                {criticalCount} CRITICAL
              </span>
            )}
            {watchlistCount > 0 && (
              <span className="text-[9.5px] font-bold px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/35">
                {watchlistCount} WATCHLIST
              </span>
            )}
            {criticalCount === 0 && watchlistCount === 0 && (
              <span className="text-[9.5px] font-semibold px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-300/80 border border-emerald-500/25">
                ALL HEALTHY
              </span>
            )}
          </div>
        </div>

        <div className="flex bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5 text-[10px] font-bold">
          <button
            type="button"
            onClick={() => setRadarTab('all')}
            className={`flex-1 py-0.5 rounded transition ${
              radarTab === 'all' ? 'bg-[#1B253B] text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            BOTH ({draftState.pool_radar.length})
          </button>
          <button
            type="button"
            onClick={() => setRadarTab('red')}
            className={`flex-1 py-0.5 rounded transition ${
              radarTab === 'red' ? 'bg-red-500/20 text-red-300' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {draftState.red_team_id}
          </button>
          <button
            type="button"
            onClick={() => setRadarTab('blue')}
            className={`flex-1 py-0.5 rounded transition ${
              radarTab === 'blue' ? 'bg-blue-500/20 text-blue-300' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {draftState.blue_team_id}
          </button>
        </div>

        {/* Games 1-4 Next-Game Cliff Warning Strip (auto-hidden in Game 5 when empty) */}
        {draftState.next_game_cliff && draftState.next_game_cliff.length > 0 && (
          <div
            title={draftState.next_game_cliff.join(' | ')}
            className="flex items-center gap-1.5 px-2 py-1 rounded-md bg-amber-500/12 border border-amber-500/35 text-[10px] text-amber-200"
          >
            <Flame className="w-3 h-3 text-amber-400 shrink-0" />
            <span className="font-extrabold uppercase tracking-wider text-amber-300 shrink-0">NEXT-GAME CLIFF</span>
            <span className="truncate text-amber-100/90">{draftState.next_game_cliff[0]}</span>
          </div>
        )}

        <div className="flex flex-col gap-1.5 max-h-[214px] overflow-y-auto pr-0.5">
          {radarPlayers.map((p) => {
            const pinch = pinchByPlayerId[p.player_id];
            const isCheckmate = pinch?.severity === 'CHECKMATE';
            const isPinchReady = pinch?.severity === 'PINCH_READY';
            const isCritical = p.alert_level === 'critical' || isCheckmate;
            const isWatchlist = !isCritical && (p.alert_level === 'watchlist' || isPinchReady);
            const isExpanded = expandedPinchId === p.player_id;

            return (
              <div
                key={p.player_id}
                onClick={() => {
                  if (isCheckmate || isPinchReady) {
                    setExpandedPinchId(isExpanded ? null : p.player_id);
                  }
                }}
                title={
                  pinch && (isCheckmate || isPinchReady)
                    ? `${pinch.recommended_sequence} (Click to expand)`
                    : p.unavailable_champions.length > 0
                    ? `Locked / banned comfort picks: ${p.unavailable_champions.join(', ')}`
                    : 'All high-mastery comfort picks available'
                }
                className={`rounded-lg px-2 py-1.5 border flex flex-col gap-1 transition ${
                  isCheckmate || isPinchReady ? 'cursor-pointer' : ''
                } ${
                  isCritical
                    ? 'bg-red-500/12 border-red-500/45 shadow-sm shadow-red-500/10'
                    : isWatchlist
                    ? 'bg-amber-500/8 border-amber-500/35'
                    : 'bg-[#0B0F19] border-[#1E293B]'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-1 flex-wrap">
                      <span
                        className={`text-[9px] font-extrabold uppercase px-1 rounded ${
                          p.side === 'blue' ? 'bg-blue-500/20 text-blue-300' : 'bg-red-500/20 text-red-300'
                        }`}
                      >
                        {p.role}
                      </span>
                      <span className="text-xs font-semibold text-slate-100 truncate">{p.player_name}</span>
                      {isCheckmate ? (
                        <span className="inline-flex items-center gap-0.5 text-[8.5px] font-extrabold px-1.5 py-0.5 rounded bg-red-600 text-white animate-pulse">
                          <Crosshair className="w-2.5 h-2.5" />
                          CHECKMATE
                        </span>
                      ) : isPinchReady ? (
                        <span className="inline-flex items-center gap-0.5 text-[8.5px] font-extrabold px-1.5 py-0.5 rounded bg-amber-500 text-[#0B0F19]">
                          <Crosshair className="w-2.5 h-2.5" />
                          PINCH READY
                        </span>
                      ) : isCritical ? (
                        <span className="text-[8.5px] font-extrabold px-1.5 py-0.5 rounded bg-red-500 text-white">
                          CRITICAL
                        </span>
                      ) : isWatchlist ? (
                        <span className="text-[8.5px] font-extrabold px-1.5 py-0.5 rounded bg-amber-500/90 text-[#0B0F19]">
                          WATCHLIST
                        </span>
                      ) : (
                        <span className="text-[8.5px] font-semibold px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400/75 border border-emerald-500/20">
                          HEALTHY
                        </span>
                      )}
                      {pinch && (isCheckmate || isPinchReady) && pinch.projected_opponent_wr_drop > 0 && (
                        <span className="text-[8.5px] font-bold tabular-nums px-1 py-0.5 rounded bg-[#0B0F19]/80 text-rose-300 border border-rose-500/35">
                          -{pinch.projected_opponent_wr_drop.toFixed(1)}% WR
                        </span>
                      )}
                    </div>
                    <div className="text-[10px] text-slate-400 tabular-nums mt-0.5 truncate">
                      <span className={isCritical ? 'text-red-300 font-bold' : isWatchlist ? 'text-amber-300 font-semibold' : ''}>
                        {p.remaining_high_mastery}/{p.total_high_mastery}
                      </span>{' '}
                      comfort left
                      {p.unavailable_champions.length > 0 && (
                        <span className="text-slate-500"> · Out: {p.unavailable_champions.slice(0, 3).join(', ')}</span>
                      )}
                    </div>
                  </div>

                  {/* Remaining comfort champion mini-avatars */}
                  <div className="flex items-center gap-1 shrink-0">
                    {p.remaining_champions.slice(0, 3).map((cid) => (
                      <div
                        key={cid}
                        className={isCritical ? 'rounded ring-1 ring-red-400/80' : ''}
                        title={`${championMap[cid]?.name ?? cid} — remaining comfort pick`}
                      >
                        <ChampionAvatar
                          championId={cid}
                          name={championMap[cid]?.name}
                          iconUrl={championMap[cid]?.icon_url}
                          size="xs"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* Compact 1-line Checkmate Pinch Action (click to expand full sequence) */}
                {pinch && (isCheckmate || isPinchReady) && pinch.recommended_sequence && (
                  <div
                    className={`text-[9.5px] leading-snug px-1.5 py-0.5 rounded bg-[#0B0F19]/75 border border-[#1E293B] text-slate-200 ${
                      isExpanded ? 'whitespace-normal' : 'truncate'
                    }`}
                  >
                    <span className={isCheckmate ? 'text-red-300 font-bold mr-1' : 'text-amber-300 font-bold mr-1'}>
                      Play:
                    </span>
                    {pinch.recommended_sequence}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* 2. Dual-Axis AI Recommender */}
      <section className="flex flex-col gap-2 pt-2 border-t border-[#1E293B] flex-1">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-[#00AEEF]" />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">
              Dual-Axis AI Recommender
            </h2>
          </div>
          {recommendations && (
            <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#00AEEF]/15 text-[#00AEEF]">
              {recommendations.acting_team_id} {recommendations.action_type.toUpperCase()}
            </span>
          )}
        </div>

        {/* Custom Electric-Blue Strategy Weight Slider */}
        <div className="bg-[#0B0F19] border border-[#1E293B] rounded-lg p-2.5">
          <div className="flex items-center justify-between text-[10px] font-semibold mb-1.5">
            <span className="text-slate-300 flex items-center gap-1">
              <SlidersHorizontal className="w-3 h-3 text-[#00AEEF]" />
              Strategy Weight
            </span>
            <span className="tabular-nums text-[10.5px] font-bold">
              <span className="text-emerald-400">Win {winWeightPct}%</span>
              <span className="text-slate-600 mx-1">/</span>
              <span className="text-amber-400">Tax {taxWeightPct}%</span>
            </span>
          </div>
          <input
            aria-label="Strategy Weight Slider"
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={alpha}
            onChange={(e) => onChangeAlpha(parseFloat(e.target.value))}
            style={{
              background: `linear-gradient(to right, #00AEEF 0%, #00AEEF ${winWeightPct}%, #1E293B ${winWeightPct}%, #1E293B 100%)`,
            }}
            className="esports-slider"
          />
          <div className="flex justify-between text-[9.5px] text-slate-400 mt-1 tabular-nums">
            <span>Fearless Tax ({taxWeightPct}%)</span>
            <span>Win Delta ({winWeightPct}%)</span>
          </div>
        </div>

        {/* Top 5 Recommendation Cards */}
        {draftState.is_complete ? (
          <div className="bg-[#0B0F19] border border-[#1E293B] rounded-lg p-4 text-center text-xs text-slate-400">
            Draft complete (20/20). Advance to the next game to continue BO5 recommendations.
          </div>
        ) : (
          <div className={`flex flex-col gap-1.5 ${isRecommending ? 'opacity-65' : ''}`}>
            {(recommendations?.recommendations ?? []).map((item, idx) => {
              const isTop = idx === 0;
              const winPctBar = Math.max(8, Math.min(100, Math.round((item.current_win_delta + 0.06) * 750)));
              const taxPctBar = Math.max(8, Math.min(100, Math.round(item.fearless_tax * 100)));
              return (
                <button
                  key={item.champion_id}
                  type="button"
                  onClick={() => onExecuteRecommendation(item.champion_id)}
                  className={`relative w-full text-left rounded-lg p-2 transition group border ${
                    isTop
                      ? 'bg-[#1B253B] border-[#00AEEF]/50 border-l-2 border-l-[#00AEEF] hover:bg-[#23304d] hover:border-[#00AEEF]'
                      : 'bg-[#1B253B]/75 border-[#1E293B] hover:bg-[#23304d] hover:border-[#00AEEF]'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <span
                      className={`text-[10px] font-extrabold tabular-nums w-3.5 ${
                        isTop ? 'text-[#00AEEF]' : 'text-slate-500'
                      }`}
                    >
                      #{idx + 1}
                    </span>
                    <ChampionAvatar
                      championId={item.champion_id}
                      name={item.champion_name}
                      iconUrl={item.icon_url}
                      size="sm"
                    />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-1">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-xs font-bold text-white group-hover:text-[#00AEEF] truncate">
                            {item.champion_name}
                          </span>
                          {isTop && (
                            <span className="text-[8px] font-extrabold uppercase tracking-wider px-1.5 py-[1px] rounded bg-[#00AEEF]/20 text-[#00AEEF] border border-[#00AEEF]/40 shrink-0">
                              TOP {actionVerb.toUpperCase()}
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          <span className="hidden group-hover:inline-block text-[9px] font-bold px-1.5 py-[1px] rounded bg-[#00AEEF] text-[#0B0F19]">
                            Click to {actionVerb}
                          </span>
                          <span className="text-xs font-extrabold tabular-nums text-[#00AEEF]">
                            {(item.composite_score * 100).toFixed(0)}
                          </span>
                        </div>
                      </div>

                      {/* Dual progress bars */}
                      <div className="grid grid-cols-2 gap-1.5 mt-1">
                        <div>
                          <div className="flex justify-between text-[9px] text-slate-400 tabular-nums">
                            <span>WinΔ</span>
                            <span className="text-emerald-400 font-semibold">
                              {item.current_win_delta >= 0 ? '+' : ''}
                              {(item.current_win_delta * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="h-1 bg-[#0B0F19] rounded-full overflow-hidden mt-0.5">
                            <div className="h-full bg-emerald-400" style={{ width: `${winPctBar}%` }} />
                          </div>
                        </div>

                        <div>
                          <div className="flex justify-between text-[9px] text-slate-400 tabular-nums">
                            <span>Tax</span>
                            <span className="text-amber-400 font-semibold">{(item.fearless_tax * 100).toFixed(0)}</span>
                          </div>
                          <div className="h-1 bg-[#0B0F19] rounded-full overflow-hidden mt-0.5">
                            <div className="h-full bg-amber-400" style={{ width: `${taxPctBar}%` }} />
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Reason Tags */}
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {item.reason_tags.map((tag, tIdx) => (
                      <span
                        key={tIdx}
                        className="text-[9.5px] px-1.5 py-0.5 rounded bg-[#0B0F19] border border-[#1E293B] text-slate-300"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </section>
    </aside>
  );
};
