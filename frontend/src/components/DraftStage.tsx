import React, { useMemo, useState } from 'react';
import { CheckCircle2, Lock, RotateCcw, Search, Undo2 } from 'lucide-react';
import type { Champion, DraftEvaluateResponse, PreviousGame, Role } from '../types/api';
import { ChampionAvatar } from './ChampionAvatar';

interface DraftStageProps {
  champions: Champion[];
  championMap: Record<string, Champion>;
  previousGames: PreviousGame[];
  draftState: DraftEvaluateResponse | null;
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
  onSelectChampion,
  onUndo,
  onResetGame,
  onCompleteAndAdvance,
}) => {
  const [roleFilter, setRoleFilter] = useState<'all' | Role>('all');
  const [search, setSearch] = useState('');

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

  const nextSlot = draftState.next_slot;
  const blueWinPct = Math.round(draftState.blue_win_prob * 100);
  const redWinPct = 100 - blueWinPct;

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
    <main className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex flex-col gap-2.5 overflow-hidden h-full">
      {/* 1. Global Fearless Lock Wall */}
      <section className="bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2.5 py-2 shrink-0">
        <div className="flex items-center justify-between gap-2 mb-1.5">
          <div className="flex items-center gap-1.5">
            <Lock className="w-3.5 h-3.5 text-amber-400" />
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-200">
              Global Fearless Lock
            </span>
          </div>
          <span className="text-[10px] font-bold tabular-nums px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
            {draftState.fearless_locked.length} Locked
          </span>
        </div>

        {activeGames.length === 0 ? (
          <p className="text-[11px] text-slate-500">Game 1 — No champions globally locked yet.</p>
        ) : (
          <div className="flex flex-col gap-1.5">
            {activeGames.map((g) => (
              <div key={g.game_number} className="flex items-center gap-2 overflow-x-auto overflow-y-hidden">
                <span className="text-[10px] font-bold text-slate-400 shrink-0 w-12 tabular-nums">
                  Game {g.game_number}
                </span>
                <div className="flex items-center gap-1.5">
                  {[...g.blue_picks, ...g.red_picks].map((cid) => {
                    const champ = championMap[cid];
                    return (
                      <div key={`${g.game_number}-${cid}`} className="relative shrink-0" title={`${champ?.name ?? cid} (Locked in Game ${g.game_number})`}>
                        <ChampionAvatar
                          championId={cid}
                          name={champ?.name}
                          iconUrl={champ?.icon_url}
                          size="xs"
                          grayscale
                        />
                        <Lock className="w-2.5 h-2.5 text-amber-400 absolute -bottom-0.5 -right-0.5 bg-[#0B0F19] rounded-full p-0.5" />
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 2. Active Phase Header + Controls */}
      <div className="flex items-center justify-between gap-2 shrink-0 flex-wrap">
        <div className="flex items-center gap-2">
          <span
            className={`text-[11px] font-bold px-2.5 py-1 rounded-md border tabular-nums ${
              !nextSlot
                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                : nextSlot.side === 'blue'
                ? 'bg-blue-500/15 text-blue-300 border-blue-500/40'
                : 'bg-red-500/15 text-red-300 border-red-500/40'
            }`}
          >
            {activeBannerText}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={onUndo}
            disabled={draftState.completed_steps === 0}
            className="flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#1B253B] hover:bg-[#24324e] border border-[#1E293B] text-[11px] font-semibold text-slate-200 disabled:opacity-40 transition"
          >
            <Undo2 className="w-3 h-3" />
            <span>Undo Step</span>
          </button>
          <button
            type="button"
            onClick={onResetGame}
            disabled={draftState.completed_steps === 0}
            className="flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#1B253B] hover:bg-[#24324e] border border-[#1E293B] text-[11px] font-semibold text-slate-200 disabled:opacity-40 transition"
          >
            <RotateCcw className="w-3 h-3" />
            <span>Reset Game</span>
          </button>
          {draftState.is_complete && draftState.current_game < 5 && (
            <button
              type="button"
              onClick={onCompleteAndAdvance}
              className="flex items-center gap-1 px-2.5 py-1 rounded-md bg-emerald-500 hover:bg-emerald-400 text-[#0B0F19] text-[11px] font-bold transition shadow-sm shadow-emerald-500/25"
            >
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Complete Game -&gt; Advance to Game {draftState.current_game + 1}</span>
            </button>
          )}
        </div>
      </div>

      {/* 3. 20-Step Pro BP Board (Blue vs Red) */}
      <section className="grid grid-cols-2 gap-2.5 shrink-0">
        {/* Blue Side */}
        <div className="bg-[#0B0F19] border border-blue-500/25 rounded-lg p-2">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-bold text-blue-400 uppercase tracking-wider">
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
                      <span className="text-[9px] text-slate-600 font-bold">B{idx + 1}</span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-5 gap-1.5">
            {[0, 1, 2, 3, 4].map((idx) => {
              const cid = draftState.blue_picks[idx];
              const active = isSlotActive('blue', 'pick', idx);
              const champ = cid ? championMap[cid] : undefined;
              return (
                <div
                  key={`bp-${idx}`}
                  className={`rounded-md border p-1 flex flex-col items-center justify-center min-h-[54px] ${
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
                    <span className={`text-[10px] font-bold ${active ? 'text-[#00AEEF]' : 'text-slate-600'}`}>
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
                      <span className="text-[9px] text-slate-600 font-bold">B{idx + 1}</span>
                    )}
                  </div>
                );
              })}
            </div>
            <span className="text-[11px] font-bold text-red-400 uppercase tracking-wider">
              {draftState.red_team_id} · Red
            </span>
          </div>

          <div className="grid grid-cols-5 gap-1.5">
            {[0, 1, 2, 3, 4].map((idx) => {
              const cid = draftState.red_picks[idx];
              const active = isSlotActive('red', 'pick', idx);
              const champ = cid ? championMap[cid] : undefined;
              return (
                <div
                  key={`rp-${idx}`}
                  className={`rounded-md border p-1 flex flex-col items-center justify-center min-h-[54px] ${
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
                    <span className={`text-[10px] font-bold ${active ? 'text-[#00AEEF]' : 'text-slate-600'}`}>
                      {active ? 'ACTIVE' : `P${idx + 1}`}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 4. Live Win Probability Bar & Comp Dimensions */}
      <section className="bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2.5 py-2 shrink-0">
        <div className="flex items-center justify-between text-[11px] font-bold tabular-nums mb-1">
          <span className="text-blue-400">
            {draftState.blue_team_id} {blueWinPct}%
          </span>
          <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            Live Draft Win Probability
          </span>
          <span className="text-red-400">
            {redWinPct}% {draftState.red_team_id}
          </span>
        </div>
        <div className="h-2 w-full rounded-full overflow-hidden flex bg-[#131B2E]">
          <div className="bg-[#3B82F6] transition-all duration-300" style={{ width: `${blueWinPct}%` }} />
          <div className="bg-[#EF4444] transition-all duration-300" style={{ width: `${redWinPct}%` }} />
        </div>
        <div className="flex items-center justify-between gap-2 mt-1.5 text-[10px]">
          <div className="flex items-center gap-1 flex-wrap">
            <span className="px-1.5 py-0.5 rounded bg-[#1B253B] text-slate-300 tabular-nums">
              AP {draftState.blue_comp.ap_count} / AD {draftState.blue_comp.ad_count}
            </span>
            {draftState.blue_comp.has_engage && (
              <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-300">Engage</span>
            )}
            {draftState.blue_comp.has_frontline && (
              <span className="px-1.5 py-0.5 rounded bg-sky-500/15 text-sky-300">Frontline</span>
            )}
            {draftState.blue_comp.warnings.map((w) => (
              <span key={`bw-${w}`} className="px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300">
                {w}
              </span>
            ))}
          </div>
          <div className="flex items-center gap-1 flex-wrap justify-end">
            {draftState.red_comp.warnings.map((w) => (
              <span key={`rw-${w}`} className="px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300">
                {w}
              </span>
            ))}
            {draftState.red_comp.has_frontline && (
              <span className="px-1.5 py-0.5 rounded bg-sky-500/15 text-sky-300">Frontline</span>
            )}
            {draftState.red_comp.has_engage && (
              <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-300">Engage</span>
            )}
            <span className="px-1.5 py-0.5 rounded bg-[#1B253B] text-slate-300 tabular-nums">
              AP {draftState.red_comp.ap_count} / AD {draftState.red_comp.ad_count}
            </span>
          </div>
        </div>
      </section>

      {/* 5. Champion Pool Grid (173 Champions) */}
      <section className="flex-1 min-h-0 flex flex-col gap-2">
        <div className="flex items-center justify-between gap-2 shrink-0">
          <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5">
            {ROLE_TABS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setRoleFilter(tab.key)}
                className={`px-2 py-0.5 rounded text-[11px] font-bold transition ${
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
                      ? 'border-[#1E293B]/60 bg-[#0B0F19]/60 cursor-not-allowed opacity-60'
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
