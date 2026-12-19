import React, { useState } from 'react';
import { Crosshair, Flame, ShieldAlert, Swords, TrendingUp } from 'lucide-react';
import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { Champion, ScoutingCard } from '../types/api';
import { ChampionAvatar } from './ChampionAvatar';

interface ScoutingPanelProps {
  blueTeamId: string;
  redTeamId: string;
  scoutingSide: 'red' | 'blue';
  onChangeScoutingSide: (side: 'red' | 'blue') => void;
  card: ScoutingCard | null;
  championMap: Record<string, Champion>;
}

export const ScoutingPanel: React.FC<ScoutingPanelProps> = ({
  blueTeamId,
  redTeamId,
  scoutingSide,
  onChangeScoutingSide,
  card,
  championMap,
}) => {
  const [activeTab, setActiveTab] = useState<'macro' | 'draft'>('macro');

  if (!card) {
    return (
      <aside className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex items-center justify-center text-xs text-slate-400">
        Loading scouting intelligence...
      </aside>
    );
  }

  const m = card.metrics_0_15;
  const cov = card.metric_coverage;
  const st = card.side_tendencies;
  const seriesIds = card.evidence_series_ids ?? [];

  const tiltData = [
    { lane: 'TOP', pct: Math.round(m.lane_resource_tilt.top * 100), color: '#00AEEF' },
    { lane: 'MID', pct: Math.round(m.lane_resource_tilt.mid * 100), color: '#3B82F6' },
    { lane: 'BOT', pct: Math.round(m.lane_resource_tilt.bot * 100), color: '#10B981' },
  ];

  return (
    <aside className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex flex-col gap-2.5 overflow-y-auto h-full">
      {/* Header + Side Toggle */}
      <div className="flex items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <Crosshair className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200 truncate">
              Team Intelligence
            </h2>
          </div>
          <p className="text-[11px] text-slate-400 mt-0.5 truncate">
            {card.team_name} · <span className="tabular-nums font-semibold text-slate-300">{card.sample_games}</span> GRID games
          </p>
        </div>

        <div className="flex bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5 text-[10.5px] font-bold shrink-0">
          <button
            type="button"
            onClick={() => onChangeScoutingSide('red')}
            className={`px-2 py-0.5 rounded transition ${
              scoutingSide === 'red' ? 'bg-red-500/20 text-red-300' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {redTeamId}
          </button>
          <button
            type="button"
            onClick={() => onChangeScoutingSide('blue')}
            className={`px-2 py-0.5 rounded transition ${
              scoutingSide === 'blue' ? 'bg-blue-500/20 text-blue-300' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {blueTeamId}
          </button>
        </div>
      </div>

      {/* Mode Switch: 0-15m Macro | Blue / Red Draft */}
      <div className="flex bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5 text-[11px] font-bold shrink-0">
        <button
          type="button"
          onClick={() => setActiveTab('macro')}
          className={`flex-1 py-1 rounded transition ${
            activeTab === 'macro'
              ? 'bg-[#1B253B] text-[#00AEEF]'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          0–15m Macro
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('draft')}
          className={`flex-1 py-1 rounded transition ${
            activeTab === 'draft'
              ? 'bg-[#1B253B] text-[#00AEEF]'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Blue / Red Draft
        </button>
      </div>

      {activeTab === 'macro' ? (
        <>
          {/* 2x2 KPI Cards */}
          <div className="grid grid-cols-2 gap-2">
            <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2">
              <div className="flex items-center justify-between text-[9.5px] uppercase tracking-wider text-slate-400">
                <span>Avg GD@15</span>
                {cov && <span className="text-slate-500 tabular-nums">n={cov.gd15_games}</span>}
              </div>
              <div
                className={`text-lg font-bold tabular-nums mt-0.5 ${
                  m.gd15 >= 0 ? 'text-emerald-400' : 'text-red-400'
                }`}
              >
                {m.gd15 >= 0 ? `+${m.gd15}` : m.gd15}
              </div>
            </div>

            <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2">
              <div className="flex items-center justify-between text-[9.5px] uppercase tracking-wider text-slate-400">
                <span>First Blood</span>
                {cov && <span className="text-slate-500 tabular-nums">n={cov.first_blood_games}</span>}
              </div>
              <div className="text-lg font-bold tabular-nums text-[#00AEEF] mt-0.5">
                {(m.first_blood_rate * 100).toFixed(1)}%
              </div>
            </div>

            <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2">
              <div className="flex items-center justify-between text-[9.5px] uppercase tracking-wider text-slate-400">
                <span>Voidgrubs</span>
                {cov && <span className="text-slate-500 tabular-nums">n={cov.voidgrub_games}</span>}
              </div>
              <div className="text-lg font-bold tabular-nums text-amber-400 mt-0.5">
                {(m.voidgrubs_rate * 100).toFixed(1)}%
              </div>
            </div>

            <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2">
              <div className="flex items-center justify-between text-[9.5px] uppercase tracking-wider text-slate-400">
                <span>1st Dragon</span>
                {cov && <span className="text-slate-500 tabular-nums">n={cov.first_dragon_games}</span>}
              </div>
              <div className="text-lg font-bold tabular-nums text-sky-300 mt-0.5">
                {(m.dragons_rate * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          {/* Lane Resource Tilt Chart */}
          <div className="bg-[#0B0F19] border border-[#1E293B] rounded-lg p-2.5">
            <div className="flex items-center justify-between mb-1">
              <span className="text-[11px] font-semibold text-slate-300 flex items-center gap-1">
                <TrendingUp className="w-3 h-3 text-[#00AEEF]" />
                Turret Plate Tilt
              </span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#1B253B] text-slate-300">
                {m.objective_priority}
              </span>
            </div>
            <div className="h-[88px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={tiltData} layout="vertical" margin={{ top: 2, right: 36, left: 0, bottom: 2 }}>
                  <XAxis type="number" domain={[0, 55]} hide />
                  <YAxis
                    type="category"
                    dataKey="lane"
                    width={34}
                    tick={{ fill: '#94a3b8', fontSize: 11, fontWeight: 600 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                    contentStyle={{
                      backgroundColor: '#0F172A',
                      border: '1px solid #334155',
                      borderRadius: '8px',
                      fontSize: '11px',
                      color: '#F1F5F9',
                      boxShadow: '0 8px 24px rgba(0,0,0,0.45)',
                    }}
                    labelStyle={{ color: '#94A3B8', fontWeight: 600, marginBottom: '2px' }}
                    itemStyle={{ color: '#F1F5F9', fontWeight: 600 }}
                    formatter={(val: number) => [`${val}%`, 'Plate Share']}
                  />
                  <Bar dataKey="pct" radius={[0, 4, 4, 0]} barSize={13}>
                    {tiltData.map((entry) => (
                      <Cell key={entry.lane} fill={entry.color} />
                    ))}
                    <LabelList
                      dataKey="pct"
                      position="right"
                      formatter={(v: number) => `${v}%`}
                      style={{ fill: '#cbd5e1', fontSize: 11, fontWeight: 700 }}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 3 Anti-Strat Insights with GRID Series Provenance */}
          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-slate-300">
              <span className="flex items-center gap-1.5">
                <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                Anti-Strat Insights
              </span>
              {seriesIds.length > 0 && (
                <span className="text-[9.5px] font-mono text-slate-400">
                  GRID #{seriesIds[0]}
                </span>
              )}
            </div>
            {card.counter_takeaways.map((insight, idx) => (
              <div
                key={idx}
                className="bg-[#1B253B]/80 border border-[#1E293B] rounded-lg p-2 text-[11px] leading-snug text-slate-200 flex flex-col gap-1"
              >
                <div className="flex gap-2">
                  <span className="w-4 h-4 rounded bg-[#00AEEF]/15 text-[#00AEEF] font-bold text-[10px] flex items-center justify-center shrink-0 mt-0.5 tabular-nums">
                    {idx + 1}
                  </span>
                  <span>{insight}</span>
                </div>
                {seriesIds[idx] && (
                  <div className="pl-6">
                    <span className="inline-block text-[9px] font-mono px-1.5 py-[1px] rounded bg-[#0B0F19] border border-[#1E293B] text-slate-400">
                      GRID Series #{seriesIds[idx]}
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      ) : (
        /* Blue / Red Draft Tendencies Tab */
        <div className="flex flex-col gap-2.5">
          {st ? (
            <>
              {/* Side Win Rates */}
              <div className="grid grid-cols-2 gap-2">
                <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-2.5">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-blue-300">
                    Blue Side WR
                  </div>
                  <div className="text-xl font-extrabold tabular-nums text-white mt-0.5">
                    {(st.blue_win_rate * 100).toFixed(1)}%
                  </div>
                  <div className="text-[10px] text-slate-400 tabular-nums">{st.blue_games} GRID games</div>
                </div>
                <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-2.5">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-red-300">
                    Red Side WR
                  </div>
                  <div className="text-xl font-extrabold tabular-nums text-white mt-0.5">
                    {(st.red_win_rate * 100).toFixed(1)}%
                  </div>
                  <div className="text-[10px] text-slate-400 tabular-nums">{st.red_games} GRID games</div>
                </div>
              </div>

              {/* Blue B1 First-Pick Priorities */}
              <div className="bg-[#0B0F19] border border-blue-500/25 rounded-lg p-2.5">
                <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-blue-300 mb-2">
                  <Swords className="w-3.5 h-3.5" />
                  <span>Top-3 Blue B1 First Picks</span>
                </div>
                <div className="flex flex-col gap-1.5">
                  {st.blue_first_picks.length === 0 ? (
                    <span className="text-[11px] text-slate-500">No Blue B1 data recorded.</span>
                  ) : (
                    st.blue_first_picks.map((item, idx) => (
                      <div
                        key={item.champion_id}
                        className="flex items-center justify-between gap-2 bg-[#131B2E] border border-[#1E293B] rounded-md px-2 py-1.5"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <span className="text-[10px] font-extrabold text-slate-500 tabular-nums">#{idx + 1}</span>
                          <ChampionAvatar
                            championId={item.champion_id}
                            name={item.champion_name}
                            iconUrl={championMap[item.champion_id]?.icon_url}
                            size="xs"
                          />
                          <span className="text-xs font-semibold text-slate-100 truncate">{item.champion_name}</span>
                        </div>
                        <span className="text-[10.5px] font-bold tabular-nums text-blue-300 shrink-0">
                          {item.count}x ({(item.rate * 100).toFixed(0)}%)
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Red Ban1 Target Bans */}
              <div className="bg-[#0B0F19] border border-red-500/25 rounded-lg p-2.5">
                <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-red-300 mb-2">
                  <ShieldAlert className="w-3.5 h-3.5" />
                  <span>Top-3 Red Ban1 Targets</span>
                </div>
                <div className="flex flex-col gap-1.5">
                  {st.red_first_bans.length === 0 ? (
                    <span className="text-[11px] text-slate-500">No Red Ban1 data recorded.</span>
                  ) : (
                    st.red_first_bans.map((item, idx) => (
                      <div
                        key={item.champion_id}
                        className="flex items-center justify-between gap-2 bg-[#131B2E] border border-[#1E293B] rounded-md px-2 py-1.5"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <span className="text-[10px] font-extrabold text-slate-500 tabular-nums">#{idx + 1}</span>
                          <ChampionAvatar
                            championId={item.champion_id}
                            name={item.champion_name}
                            iconUrl={championMap[item.champion_id]?.icon_url}
                            size="xs"
                            grayscale
                          />
                          <span className="text-xs font-semibold text-slate-100 truncate">{item.champion_name}</span>
                        </div>
                        <span className="text-[10.5px] font-bold tabular-nums text-red-300 shrink-0">
                          {item.count}x ({(item.rate * 100).toFixed(0)}%)
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </>
          ) : (
            <div className="text-xs text-slate-400 p-3 text-center">No side tendency data available.</div>
          )}
        </div>
      )}

      <div className="mt-auto pt-1.5 border-t border-[#1E293B] flex items-center justify-between text-[10px] text-slate-500">
        <span className="flex items-center gap-1">
          <Flame className="w-3 h-3 text-[#00AEEF]" />
          Real GRID 2025–2026 Feed
        </span>
        <span className="tabular-nums">{card.sample_series ?? 0} series</span>
      </div>
    </aside>
  );
};
