import React, { useMemo, useState } from 'react';
import { Bot, CheckCircle2, ChevronDown, ChevronUp, Compass, Lock, RotateCcw, Search, Timer, Undo2, X } from 'lucide-react';
import type { Champion, DraftEvaluateResponse, GhostMoveResponse, PreviousGame, Role } from '../types/api';
import { ChampionAvatar } from './ChampionAvatar';

interface DraftStageProps {
  champions: Champion[];
  championMap: Record<string, Champion>;
  previousGames: PreviousGame[];
  draftState: DraftEvaluateResponse | null;
  lastGhostMove: GhostMoveResponse | null;
  stageClockSeconds: number | null;
  onDismissGhostMove: () => void;
  onSelectChampion: (championId: string) => void;
  onUndo: () => void;
  onResetGame: () => void;
  onCompleteAndAdvance: () => void;
}

const ROLE_TABS: Array<{ key: 'all' | Role; label: string }> = [
  { key: 'all', label: 'ALL' },
  { key: 'top', label: 'TOP' },
  { key: 'jng', label: 'JNG' },
  { key: 'mid', label: 'MID' },
  { key: 'bot', label: 'BOT' },
  { key: 'sup', label: 'SUP' },
];

export const DraftStage: React.FC<DraftStageProps> = ({
  champions,
  championMap,
  previousGames,
  draftState,
  lastGhostMove,
  stageClockSeconds,
  onDismissGhostMove,
  onSelectChampion,
  onUndo,
  onResetGame,
  onCompleteAndAdvance,
}) => {
  const [roleFilter, setRoleFilter] = useState<'all' | Role>('all');
  const [search, setSearch] = useState('');
  const [lockGameFilter, setLockGameFilter] = useState<'all' | number>('all');
  const [showDrivers, setShowDrivers] = useState(false);

  const fearlessSet = useMemo(() => new Set(draftState?.fearless_locked ?? []), [draftState]);
  const bannedSet = useMemo(
    () => new Set([...(draftState?.blue_bans ?? []), ...(draftState?.red_bans ?? [])]),
    [draftState]
  );
  const pickedSet = useMemo(
    () => new Set([...(draftState?.blue_picks ?? []), ...(draftState?.red_picks ?? [])]),
    [draftState]
  );

  const filteredChampions = useMemo(() => {
    const q = search.trim().toLowerCase();
    return champions.filter((c) => {
      if (roleFilter !== 'all' && !c.roles.includes(roleFilter)) return false;
      if (q && !c.name.toLowerCase().includes(q) && !c.id.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [champions, roleFilter, search]);

  if (!draftState) {
    return (
      <main className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-4 flex items-center justify-center text-xs text-slate-400">
        Loading Fearless Draft stage...
      </main>
    );
  }

  const activeGames = previousGames
    .filter((g) => g.game_number < draftState.current_game)
    .sort((a, b) => a.game_number - b.game_number);

  const visibleLockedEntries = activeGames
    .filter((g) => lockGameFilter === 'all' || g.game_number === lockGameFilter)
    .flatMap((g) =>
      [...g.blue_picks, ...g.red_picks].map((cid) => ({
        gameNumber: g.game_number,
        cid,
      }))
    );

  const nextSlot = draftState.next_slot;
  const blueWinPct = Math.round(draftState.blue_win_prob * 100);
  const redWinPct = 100 - blueWinPct;
  const ms = draftState.map_script;

  const isSlotActive = (side: 'blue' | 'red', type: 'ban' | 'pick', idx: number) => {
    if (!nextSlot || nextSlot.side !== side || nextSlot.action_type !== type) return false;
    const count =
      side === 'blue'
        ? type === 'ban'
          ? draftState.blue_bans.length
          : draftState.blue_picks.length
        : type === 'ban'
        ? draftState.red_bans.length
        : draftState.red_picks.length;
    return idx === count;
  };

  const activeBannerText = nextSlot
    ? `${nextSlot.side.toUpperCase()} ${nextSlot.action_type.toUpperCase()} · ${nextSlot.phase.toUpperCase()} (STEP ${
        nextSlot.step_index + 1
      }/20)`
    : 'DRAFT COMPLETE (20/20)';

  return (
    <main className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-2.5 flex flex-col gap-2 overflow-hidden h-full">
      {/* 1. Compact Overflow-Proof Global Fearless Lock Wall (handles 40+ locked in Game 5) */}
      <section className="bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2.5 py-1.5 shrink-0">
        <div className="flex items-center justify-between gap-2 mb-1">
          <div className="flex items-center gap-1.5">
            <Lock className="w-3 h-3 text-amber-400" />
            <span className="text-[10.5px] font-bold uppercase tracking-wider text-slate-200">
              Global Fearless Lock
            </span>
            {activeGames.length > 0 && (
              <div className="flex items-center gap-0.5 ml-1">
                <button
                  type="button"
                  onClick={() => setLockGameFilter('all')}
                  className={`px-1.5 py-[1px] rounded text-[9.5px] font-bold transition ${
                    lockGameFilter === 'all'
                      ? 'bg-amber-500/25 text-amber-300'
                      : 'text-slate-500 hover:text-slate-300'
                  }`}
                >
                  ALL
                </button>
                {activeGames.map((g) => (
                  <button
                    key={g.game_number}
                    type="button"
                    onClick={() => setLockGameFilter(g.game_number)}
                    className={`px-1.5 py-[1px] rounded text-[9.5px] font-bold tabular-nums transition ${
                      lockGameFilter === g.game_number
                        ? 'bg-amber-500/25 text-amber-300'
                        : 'text-slate-500 hover:text-slate-300'
                    }`}
                  >
                    G{g.game_number}
                  </button>
                ))}
              </div>
            )}
          </div>
          <span className="text-[10px] font-extrabold tabular-nums px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
            {draftState.fearless_locked.length} LOCKED
          </span>
        </div>

        {activeGames.length === 0 ? (
          <p className="text-[10.5px] text-slate-500">Game 1 — No champions globally locked yet.</p>
        ) : (
          <div className="flex flex-wrap items-center gap-1 max-h-[54px] overflow-y-auto pr-0.5">
            {visibleLockedEntries.map(({ gameNumber, cid }) => {
              const champ = championMap[cid];
              return (
                <div
                  key={`${gameNumber}-${cid}`}
                  className="relative shrink-0"
                  title={`${champ?.name ?? cid} — Locked in Game ${gameNumber}`}
                >
                  <ChampionAvatar
                    championId={cid}
                    name={champ?.name}
                    iconUrl={champ?.icon_url}
                    size="xs"
                    grayscale
                  />
                  <span className="absolute -bottom-0.5 -right-0.5 text-[7px] font-extrabold leading-none px-0.5 rounded bg-[#0B0F19] text-amber-400">
                    G{gameNumber}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* 2. Dismissible 1-Line Ghost Tactical Rationale Strip */}
      {lastGhostMove && (
        <div className="bg-purple-500/12 border border-purple-400/40 rounded-lg px-2.5 py-1.5 flex items-center justify-between gap-2 shrink-0 text-[11px]">
          <div className="flex items-center gap-2 min-w-0">
            <span className="flex items-center gap-1 px-1.5 py-0.5 rounded bg-purple-500/25 text-purple-200 font-extrabold text-[9.5px] shrink-0">
              <Bot className="w-3 h-3" />
              GHOST {lastGhostMove.action_type}
            </span>
            <span className="font-bold text-white shrink-0">{lastGhostMove.champion_name}</span>
            <span className="text-[10px] font-bold tabular-nums px-1.5 py-0.5 rounded bg-[#0B0F19] text-purple-300 shrink-0">
              Style {lastGhostMove.style_score}
            </span>
            <span className="text-slate-200 truncate" title={lastGhostMove.tactical_rationale}>
              {lastGhostMove.tactical_rationale}
            </span>
            {lastGhostMove.alternatives.length > 0 && (
              <span className="hidden 2xl:inline text-[10px] text-slate-400 shrink-0">
                Alt: {lastGhostMove.alternatives.map((a) => `${a.champion_name} (${a.style_score})`).join(', ')}
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={onDismissGhostMove}
            aria-label="Dismiss ghost rationale"
            className="p-0.5 rounded hover:bg-purple-500/20 text-slate-400 hover:text-white shrink-0"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* 3. Optional 30s Pro Stage Countdown Clock (only when toggled ON) */}
      {stageClockSeconds !== null && !draftState.is_complete && (
        <div
          className={`rounded-lg px-2.5 py-1 border shrink-0 flex items-center gap-2.5 ${
            stageClockSeconds <= 8
              ? 'bg-red-500/15 border-red-500/50 animate-pulse'
              : 'bg-amber-500/10 border-amber-500/35'
          }`}
        >
          <div className="flex items-center gap-1 text-[10.5px] font-extrabold tabular-nums shrink-0">
            <Timer className={`w-3.5 h-3.5 ${stageClockSeconds <= 8 ? 'text-red-400' : 'text-amber-300'}`} />
            <span className={stageClockSeconds <= 8 ? 'text-red-300' : 'text-amber-200'}>
              STAGE CLOCK · {stageClockSeconds}s
            </span>
          </div>
          <div className="flex-1 h-1.5 rounded-full bg-[#0B0F19] overflow-hidden">
            <div
              className={`h-full transition-all duration-300 ${
                stageClockSeconds <= 8 ? 'bg-red-500' : 'bg-[#00AEEF]'
              }`}
              style={{ width: `${Math.max(0, Math.min(100, (stageClockSeconds / 30) * 100))}%` }}
            />
          </div>
          <span className="text-[9.5px] text-slate-400 shrink-0">Auto-locks Top Rec at 0s</span>
        </div>
      )}

      {/* 4. Active Phase Header + Controls */}
      <div className="flex items-center justify-between gap-2 shrink-0">
        <span
          className={`text-[10.5px] font-bold px-2 py-0.5 rounded-md border tabular-nums ${
            !nextSlot
              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
              : nextSlot.side === 'blue'
              ? 'bg-blue-500/15 text-blue-300 border-blue-500/40'
              : 'bg-red-500/15 text-red-300 border-red-500/40'
          }`}
        >
          {activeBannerText}
        </span>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={onUndo}
            disabled={draftState.completed_steps === 0}
            className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#1B253B] hover:bg-[#24324e] border border-[#1E293B] text-[10.5px] font-semibold text-slate-200 disabled:opacity-40 transition"
          >
            <Undo2 className="w-3 h-3" />
            <span>Undo</span>
          </button>
          <button
            type="button"
            onClick={onResetGame}
            disabled={draftState.completed_steps === 0}
            className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#1B253B] hover:bg-[#24324e] border border-[#1E293B] text-[10.5px] font-semibold text-slate-200 disabled:opacity-40 transition"
          >
            <RotateCcw className="w-3 h-3" />
            <span>Reset</span>
          </button>
          {draftState.is_complete && draftState.current_game < 5 && (
            <button
              type="button"
              onClick={onCompleteAndAdvance}
              className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-500 hover:bg-emerald-400 text-[#0B0F19] text-[10.5px] font-bold transition"
            >
              <CheckCircle2 className="w-3 h-3" />
              <span>Advance to G{draftState.current_game + 1}</span>
            </button>
          )}
        </div>
      </div>

      {/* 4. 20-Step Pro BP Board (Blue vs Red) */}
      <section className="grid grid-cols-2 gap-2 shrink-0">
        {/* Blue Side */}
        <div className="bg-[#0B0F19] border border-blue-500/25 rounded-lg p-2">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[10.5px] font-bold text-blue-400 uppercase tracking-wider">
              Blue · {draftState.blue_team_id}
            </span>
            <div className="flex items-center gap-1">
              {[0, 1, 2, 3, 4].map((idx) => {
                const cid = draftState.blue_bans[idx];
                const active = isSlotActive('blue', 'ban', idx);
                const champ = cid ? championMap[cid] : undefined;
                return (
                  <div
                    key={`bb-${idx}`}
                    className={`w-6 h-6 rounded border flex items-center justify-center overflow-hidden ${
                      active
                        ? 'border-[#00AEEF] active-slot-glow bg-[#00AEEF]/10'
                        : 'border-[#1E293B] bg-[#131B2E]'
                    }`}
                  >
                    {cid ? (
                      <ChampionAvatar championId={cid} name={champ?.name} iconUrl={champ?.icon_url} size="xs" grayscale />
                    ) : (
                      <span className="text-[8.5px] text-slate-600 font-bold">B{idx + 1}</span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-5 gap-1">
            {[0, 1, 2, 3, 4].map((idx) => {
              const cid = draftState.blue_picks[idx];
              const active = isSlotActive('blue', 'pick', idx);
              const champ = cid ? championMap[cid] : undefined;
              return (
                <div
                  key={`bp-${idx}`}
                  className={`rounded-md border p-1 flex flex-col items-center justify-center min-h-[50px] ${
                    active
                      ? 'border-[#00AEEF] bg-[#00AEEF]/10 active-slot-glow'
                      : cid
                      ? 'border-blue-500/40 bg-[#1B253B]'
                      : 'border-[#1E293B] bg-[#131B2E]/60'
                  }`}
                >
                  {cid ? (
                    <>
                      <ChampionAvatar championId={cid} name={champ?.name} iconUrl={champ?.icon_url} size="sm" />
                      <span className="text-[9px] font-semibold text-slate-200 truncate w-full text-center mt-0.5">
                        {champ?.name ?? cid}
                      </span>
                    </>
                  ) : (
                    <span className={`text-[9.5px] font-bold ${active ? 'text-[#00AEEF]' : 'text-slate-600'}`}>
                      {active ? 'ACTIVE' : `P${idx + 1}`}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Red Side */}
        <div className="bg-[#0B0F19] border border-red-500/25 rounded-lg p-2">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-1">
              {[0, 1, 2, 3, 4].map((idx) => {
                const cid = draftState.red_bans[idx];
                const active = isSlotActive('red', 'ban', idx);
                const champ = cid ? championMap[cid] : undefined;
                return (
                  <div
                    key={`rb-${idx}`}
                    className={`w-6 h-6 rounded border flex items-center justify-center overflow-hidden ${
                      active
                        ? 'border-[#00AEEF] active-slot-glow bg-[#00AEEF]/10'
                        : 'border-[#1E293B] bg-[#131B2E]'
                    }`}
                  >
                    {cid ? (
                      <ChampionAvatar championId={cid} name={champ?.name} iconUrl={champ?.icon_url} size="xs" grayscale />
                    ) : (
                      <span className="text-[8.5px] text-slate-600 font-bold">B{idx + 1}</span>
                    )}
                  </div>
                );
              })}
            </div>
            <span className="text-[10.5px] font-bold text-red-400 uppercase tracking-wider">
              {draftState.red_team_id} · Red
            </span>
          </div>

          <div className="grid grid-cols-5 gap-1">
            {[0, 1, 2, 3, 4].map((idx) => {
              const cid = draftState.red_picks[idx];
              const active = isSlotActive('red', 'pick', idx);
              const champ = cid ? championMap[cid] : undefined;
              return (
                <div
                  key={`rp-${idx}`}
                  className={`rounded-md border p-1 flex flex-col items-center justify-center min-h-[50px] ${
                    active
                      ? 'border-[#00AEEF] bg-[#00AEEF]/10 active-slot-glow'
                      : cid
                      ? 'border-red-500/40 bg-[#1B253B]'
                      : 'border-[#1E293B] bg-[#131B2E]/60'
                  }`}
                >
                  {cid ? (
                    <>
                      <ChampionAvatar championId={cid} name={champ?.name} iconUrl={champ?.icon_url} size="sm" />
                      <span className="text-[9px] font-semibold text-slate-200 truncate w-full text-center mt-0.5">
                        {champ?.name ?? cid}
                      </span>
                    </>
                  ) : (
                    <span className={`text-[9.5px] font-bold ${active ? 'text-[#00AEEF]' : 'text-slate-600'}`}>
                      {active ? 'ACTIVE' : `P${idx + 1}`}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 5. Live Draft Win Probability + 95% CI + Real-Time Attribution Drivers */}
      <section className="bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2.5 py-1.5 shrink-0">
        <div className="flex items-center justify-between text-[10.5px] font-bold tabular-nums mb-1 gap-2">
          <span className="text-blue-400">
            {draftState.blue_team_id} {(draftState.blue_win_prob * 100).toFixed(1)}%{' '}
            <span className="text-[9.5px] font-semibold text-slate-400">
              ±{draftState.win_prob_ci?.margin_of_error.toFixed(1) ?? '3.0'}%
            </span>
          </span>
          <div className="flex items-center gap-1.5">
            <span className="text-[9.5px] font-semibold text-slate-400 hidden sm:inline">
              Pure BP {(draftState.pure_draft_blue_win_prob * 100).toFixed(1)}%
            </span>
            <button
              type="button"
              onClick={() => setShowDrivers((v) => !v)}
              className="flex items-center gap-0.5 text-[9.5px] font-bold px-1.5 py-[1px] rounded bg-[#1B253B] hover:bg-[#24324e] text-[#00AEEF] border border-[#00AEEF]/30 transition"
            >
              <span>Why?</span>
              {showDrivers ? <ChevronUp className="w-2.5 h-2.5" /> : <ChevronDown className="w-2.5 h-2.5" />}
            </button>
          </div>
          <span className="text-red-400">
            {((1 - draftState.blue_win_prob) * 100).toFixed(1)}% {draftState.red_team_id}
          </span>
        </div>
        <div className="h-1.5 w-full rounded-full overflow-hidden flex bg-[#131B2E]">
          <div className="bg-[#3B82F6] transition-all duration-300" style={{ width: `${blueWinPct}%` }} />
          <div className="bg-[#EF4444] transition-all duration-300" style={{ width: `${redWinPct}%` }} />
        </div>

        {/* Compact Top-3 Attribution Pills + Comp Tags */}
        <div className="flex items-center justify-between gap-2 mt-1 text-[9.5px] flex-wrap">
          <div className="flex items-center gap-1 flex-wrap">
            {(draftState.win_prob_attribution ?? []).slice(0, 3).map((d) => (
              <span
                key={d.key}
                title={d.detail}
                className={`px-1.5 py-[1px] rounded font-semibold tabular-nums border ${
                  d.delta_pct >= 0
                    ? 'bg-blue-500/10 text-blue-300 border-blue-500/25'
                    : 'bg-red-500/10 text-red-300 border-red-500/25'
                }`}
              >
                {d.delta_pct >= 0 ? '+' : ''}
                {d.delta_pct.toFixed(1)}% {d.label}
              </span>
            ))}
          </div>
          <div className="flex items-center gap-1 text-slate-400 tabular-nums">
            <span className="px-1.5 py-[1px] rounded bg-[#1B253B] text-slate-300">
              B: {draftState.blue_comp.ap_count}AP/{draftState.blue_comp.ad_count}AD
            </span>
            <span className="px-1.5 py-[1px] rounded bg-[#1B253B] text-slate-300">
              R: {draftState.red_comp.ap_count}AP/{draftState.red_comp.ad_count}AD
            </span>
          </div>
        </div>

        {/* Expandable Log-Odds Attribution Waterfall */}
        {showDrivers && (draftState.win_prob_attribution ?? []).length > 0 && (
          <div className="mt-1.5 pt-1.5 border-t border-[#1E293B] grid grid-cols-1 gap-1">
            {draftState.win_prob_attribution.map((d) => (
              <div key={`wf-${d.key}`} className="flex items-center justify-between gap-2 text-[10px]">
                <span className="text-slate-200 font-semibold truncate">
                  {d.label} <span className="text-slate-400 font-normal">· {d.detail}</span>
                </span>
                <span
                  className={`font-extrabold tabular-nums shrink-0 ${
                    d.delta_pct >= 0 ? 'text-blue-400' : 'text-red-400'
                  }`}
                >
                  {d.delta_pct >= 0 ? '+' : ''}
                  {d.delta_pct.toFixed(1)}%
                </span>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 6. Compact Live 0-15m Map Script Strip (~68px) */}
      {ms && (
        <section className="bg-[#0B0F19] border border-[#00AEEF]/30 rounded-lg px-2.5 py-1.5 shrink-0 flex flex-col gap-1">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-1.5">
              <Compass className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
              <span className="text-[10px] font-extrabold uppercase tracking-wider text-[#00AEEF]">
                Live 0–15m Map Script
              </span>
              <div className="flex items-center gap-1 ml-1">
                {ms.lane_prio.map((lp) => (
                  <span
                    key={lp.lane}
                    className={`text-[9.5px] font-bold px-1.5 py-[1px] rounded border ${
                      lp.favored_side === 'blue'
                        ? 'bg-blue-500/15 text-blue-300 border-blue-500/35'
                        : lp.favored_side === 'red'
                        ? 'bg-red-500/15 text-red-300 border-red-500/35'
                        : 'bg-[#1B253B] text-slate-300 border-[#1E293B]'
                    }`}
                  >
                    {lp.lane}: {lp.label}
                  </span>
                ))}
              </div>
            </div>

            {/* 6m Voidgrub vs 5m 1st Dragon Mini-Edges */}
            <div className="flex items-center gap-2.5 text-[9.5px] font-bold tabular-nums">
              <div className="flex items-center gap-1">
                <span className="text-amber-300">6m Grubs</span>
                <div className="w-14 h-1.5 rounded-full overflow-hidden flex bg-[#131B2E]">
                  <div className="bg-[#3B82F6]" style={{ width: `${ms.voidgrub_edge.blue_pct}%` }} />
                  <div className="bg-[#EF4444]" style={{ width: `${ms.voidgrub_edge.red_pct}%` }} />
                </div>
                <span className="text-slate-300">
                  {ms.voidgrub_edge.blue_pct}/{ms.voidgrub_edge.red_pct}
                </span>
              </div>

              <div className="flex items-center gap-1">
                <span className="text-sky-300">5m Drake</span>
                <div className="w-14 h-1.5 rounded-full overflow-hidden flex bg-[#131B2E]">
                  <div className="bg-[#3B82F6]" style={{ width: `${ms.first_dragon_edge.blue_pct}%` }} />
                  <div className="bg-[#EF4444]" style={{ width: `${ms.first_dragon_edge.red_pct}%` }} />
                </div>
                <span className="text-slate-300">
                  {ms.first_dragon_edge.blue_pct}/{ms.first_dragon_edge.red_pct}
                </span>
              </div>
            </div>
          </div>

          <div className="text-[10.5px] text-slate-200 truncate" title={ms.jungle_call}>
            <span className="font-bold text-amber-300 mr-1">Jungle Call:</span>
            <span>{ms.jungle_call}</span>
          </div>
        </section>
      )}

      {/* 7. Champion Pool Grid (173 Champions) */}
      <section className="flex-1 min-h-0 flex flex-col gap-1.5">
        <div className="flex items-center justify-between gap-2 shrink-0">
          <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5">
            {ROLE_TABS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setRoleFilter(tab.key)}
                className={`px-2 py-0.5 rounded text-[10.5px] font-bold transition ${
                  roleFilter === tab.key
                    ? 'bg-[#00AEEF] text-[#0B0F19]'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="relative flex-1 max-w-[220px]">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search 173 champions..."
              className="w-full bg-[#0B0F19] border border-[#1E293B] rounded-lg pl-8 pr-2.5 py-1 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-[#00AEEF]"
            />
          </div>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto pr-1">
          <div className="grid grid-cols-6 sm:grid-cols-7 xl:grid-cols-8 2xl:grid-cols-10 gap-1.5">
            {filteredChampions.map((champ) => {
              const isLocked = fearlessSet.has(champ.id);
              const isBanned = bannedSet.has(champ.id);
              const isPicked = pickedSet.has(champ.id);
              const disabled = isLocked || isBanned || isPicked || draftState.is_complete;

              let statusBadge: string | null = null;
              let badgeClass = '';
              if (isLocked) {
                statusBadge = 'LOCKED';
                badgeClass = 'bg-amber-500 text-[#0B0F19]';
              } else if (isBanned) {
                statusBadge = 'BANNED';
                badgeClass = 'bg-red-600 text-white';
              } else if (isPicked) {
                statusBadge = 'PICKED';
                badgeClass = 'bg-blue-600 text-white';
              }

              return (
                <button
                  key={champ.id}
                  type="button"
                  disabled={disabled}
                  onClick={() => onSelectChampion(champ.id)}
                  className={`group rounded-lg p-1.5 border flex flex-col items-center transition ${
                    disabled
                      ? 'border-[#1E293B]/60 bg-[#0B0F19]/60 cursor-not-allowed opacity-55'
                      : 'border-[#1E293B] bg-[#1B253B]/70 hover:border-[#00AEEF] hover:bg-[#1B253B] cursor-pointer'
                  }`}
                >
                  <div className="relative">
                    <ChampionAvatar
                      championId={champ.id}
                      name={champ.name}
                      iconUrl={champ.icon_url}
                      size="md"
                      grayscale={disabled}
                    />
                    {statusBadge && (
                      <span
                        className={`absolute -bottom-1 left-1/2 -translate-x-1/2 px-1.5 py-[1px] text-[7.5px] font-extrabold tracking-tight rounded shadow-sm whitespace-nowrap ${badgeClass}`}
                      >
                        {statusBadge}
                      </span>
                    )}
                  </div>
                  <span className="text-[10px] text-slate-200 truncate w-full text-center mt-1.5 font-medium">
                    {champ.name}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </section>
    </main>
  );
};
