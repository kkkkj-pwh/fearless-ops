import React from 'react';
import { Crosshair, Flame, ShieldAlert, TrendingUp } from 'lucide-react';
import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { ScoutingCard } from '../types/api';

interface ScoutingPanelProps {
  blueTeamId: string;
  redTeamId: string;
  scoutingSide: 'red' | 'blue';
  onChangeScoutingSide: (side: 'red' | 'blue') => void;
  card: ScoutingCard | null;
}

export const ScoutingPanel: React.FC<ScoutingPanelProps> = ({
  blueTeamId,
  redTeamId,
  scoutingSide,
  onChangeScoutingSide,
  card,
}) => {
  if (!card) {
    return (
      <aside className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex items-center justify-center text-xs text-slate-400">
        Loading scouting intelligence...
      </aside>
    );
  }

  const m = card.metrics_0_15;
  const tiltData = [
    { lane: 'TOP', pct: Math.round(m.lane_resource_tilt.top * 100), color: '#00AEEF' },
    { lane: 'MID', pct: Math.round(m.lane_resource_tilt.mid * 100), color: '#3B82F6' },
    { lane: 'BOT', pct: Math.round(m.lane_resource_tilt.bot * 100), color: '#10B981' },
  ];

  return (
    <aside className="bg-[#131B2E] border border-[#1E293B] rounded-xl p-3 flex flex-col gap-3 overflow-y-auto h-full">
      {/* Header + Side Toggle */}
      <div className="flex items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-1.5">
            <Crosshair className="w-3.5 h-3.5 text-[#00AEEF]" />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">
              Macro Scouting (0-15m)
            </h2>
          </div>
          <p className="text-[11px] text-slate-400 mt-0.5">
            {card.team_name} · <span className="tabular-nums">{card.sample_games}</span> pro games
          </p>
        </div>

        <div className="flex bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5 text-[11px] font-semibold">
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

      {/* 2x2 KPI Cards */}
      <div className="grid grid-cols-2 gap-2">
        <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2.5">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">Avg GD@15</div>
          <div
            className={`text-lg font-bold tabular-nums mt-0.5 ${
              m.gd15 >= 0 ? 'text-emerald-400' : 'text-red-400'
            }`}
          >
            {m.gd15 >= 0 ? `+${m.gd15}` : m.gd15}
          </div>
        </div>

        <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2.5">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">First Blood %</div>
          <div className="text-lg font-bold tabular-nums text-[#00AEEF] mt-0.5">
            {(m.first_blood_rate * 100).toFixed(1)}%
          </div>
        </div>

        <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2.5">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">Voidgrub Priority</div>
          <div className="text-lg font-bold tabular-nums text-amber-400 mt-0.5">
            {(m.voidgrubs_rate * 100).toFixed(1)}%
          </div>
        </div>

        <div className="bg-[#1B253B] border border-[#1E293B] rounded-lg p-2.5">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">1st Dragon %</div>
          <div className="text-lg font-bold tabular-nums text-sky-300 mt-0.5">
            {(m.dragons_rate * 100).toFixed(1)}%
          </div>
        </div>
      </div>

      {/* Lane Resource Tilt Chart */}
      <div className="bg-[#0B0F19] border border-[#1E293B] rounded-lg p-2.5">
        <div className="flex items-center justify-between mb-1.5">
          <span className="text-[11px] font-semibold text-slate-300 flex items-center gap-1">
            <TrendingUp className="w-3 h-3 text-[#00AEEF]" />
            Lane Resource Tilt
          </span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#1B253B] text-slate-300">
            {m.objective_priority}
          </span>
        </div>
        <div className="h-24 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={tiltData} layout="vertical" margin={{ top: 2, right: 36, left: 0, bottom: 2 }}>
              <XAxis type="number" domain={[0, 50]} hide />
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
                formatter={(val: number) => [`${val}%`, 'Resource Share']}
              />
              <Bar dataKey="pct" radius={[0, 4, 4, 0]} barSize={14}>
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

      {/* 3 Anti-Strat Insights */}
      <div className="flex flex-col gap-2">
        <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-300">
          <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
          <span>Anti-Strat Insights</span>
        </div>
        {card.counter_takeaways.map((insight, idx) => (
          <div
            key={idx}
            className="bg-[#1B253B]/80 border border-[#1E293B] rounded-lg p-2.5 text-[11.5px] leading-relaxed text-slate-200 flex gap-2"
          >
            <span className="w-4 h-4 rounded bg-[#00AEEF]/15 text-[#00AEEF] font-bold text-[10px] flex items-center justify-center shrink-0 mt-0.5 tabular-nums">
              {idx + 1}
            </span>
            <span>{insight}</span>
          </div>
        ))}
      </div>

      <div className="mt-auto pt-2 border-t border-[#1E293B] flex items-center gap-1.5 text-[10px] text-slate-500">
        <Flame className="w-3 h-3 text-[#00AEEF]" />
        <span>0-15m pro-play telemetry · Zero-spreadsheet scouting</span>
      </div>
    </aside>
  );
};
