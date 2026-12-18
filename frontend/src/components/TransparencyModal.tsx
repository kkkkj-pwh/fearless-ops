import React, { useState } from 'react';
import { CheckCircle2, Cpu, Database, UploadCloud, X } from 'lucide-react';
import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import type { ScoutingCard, TransparencyResponse } from '../types/api';

interface TransparencyModalProps {
  data: TransparencyResponse | null;
  targetTeamId: string;
  onClose: () => void;
  onImported: (updated: ScoutingCard, refreshedMeta: TransparencyResponse, matchId: string) => void;
}

function formatMathNote(note: string): string {
  return note
    .replace(/<=/g, '≤')
    .replace(/>=/g, '≥')
    .replace(/\*/g, '×')
    .replace(/game_horizon/g, 'H(g)');
}

export const TransparencyModal: React.FC<TransparencyModalProps> = ({
  data,
  targetTeamId,
  onClose,
  onImported,
}) => {
  const [importing, setImporting] = useState(false);
  const [importMsg, setImportMsg] = useState<string | null>(null);

  if (!data) return null;

  const handleLoadSampleGrid = async () => {
    setImporting(true);
    setImportMsg(null);
    try {
      const sampleId = 'GRID-LTA-2026-W8-DEMO';
      const res = await api.importGridMatch({
        match_id: sampleId,
        team_id: targetTeamId,
        opponent_team_id: targetTeamId === 'FLY' ? 'C9' : 'FLY',
        gd15: 1850,
        first_blood: true,
        voidgrubs_secured: 5,
        dragons_secured: 1,
        lane_resource_tilt: { top: 0.42, mid: 0.34, bot: 0.24 },
      });
      const meta = await api.getTransparency();
      onImported(res.updated_scouting, meta, res.match_id);
      setImportMsg(
        `Imported ${res.match_id} for ${res.team_id} — Scouting sample recalibrated to n=${res.updated_scouting.sample_games} (Avg GD@15: +${res.updated_scouting.metrics_0_15.gd15}).`
      );
    } catch (err) {
      setImportMsg(err instanceof Error ? err.message : 'GRID import failed');
    } finally {
      setImporting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Model & Data Transparency"
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div className="bg-[#131B2E] border border-[#1E293B] rounded-xl w-full max-w-2xl max-h-[88vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-4 py-3 border-b border-[#1E293B] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#00AEEF]/15 border border-[#00AEEF]/35 flex items-center justify-center">
              <Cpu className="w-4 h-4 text-[#00AEEF]" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white">Model &amp; Data Transparency</h3>
              <p className="text-[11px] text-slate-400">
                Inspect ML feature weights, Fearless Tax math, and live GRID telemetry ingestion
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close transparency modal"
            className="p-1.5 rounded-lg hover:bg-[#1B253B] text-slate-400 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="p-4 overflow-y-auto flex flex-col gap-3.5 bg-[#0B0F19]">
          {/* Source & Patch KPIs */}
          <div className="grid grid-cols-3 gap-2">
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="text-[10px] uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <Database className="w-3 h-3 text-[#00AEEF]" /> Data Source
              </div>
              <div className="text-xs font-bold text-slate-100 mt-1 truncate" title={data.data_source}>
                {data.data_source}
              </div>
            </div>
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">DDragon Patch</div>
              <div className="text-xs font-bold text-[#00AEEF] tabular-nums mt-1">
                Patch {data.patch_version} ({data.champions_count} champs)
              </div>
            </div>
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">Scouting Coverage</div>
              <div className="text-xs font-bold text-emerald-400 tabular-nums mt-1">
                {data.teams_count} Teams · {data.total_scouting_games} Games
              </div>
            </div>
          </div>

          {/* Win Model Feature Importance Chart */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-bold text-white">{data.model_name}</span>
              <span className="text-[10px] text-slate-400">Normalized Feature Contribution (%)</span>
            </div>
            <p className="text-[11px] text-slate-400 mb-2">{data.model_description}</p>
            <div className="h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.feature_weights}
                  layout="vertical"
                  margin={{ top: 2, right: 42, left: 6, bottom: 2 }}
                >
                  <XAxis type="number" domain={[0, 35]} hide />
                  <YAxis
                    type="category"
                    dataKey="feature"
                    width={138}
                    tick={{ fill: '#cbd5e1', fontSize: 11, fontWeight: 500 }}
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
                    formatter={(val: number) => [`${val}%`, 'Contribution']}
                  />
                  <Bar dataKey="importance_pct" radius={[0, 4, 4, 0]} barSize={13}>
                    {data.feature_weights.map((entry, idx) => (
                      <Cell key={entry.feature} fill={idx < 2 ? '#00AEEF' : idx < 4 ? '#3B82F6' : '#64748b'} />
                    ))}
                    <LabelList
                      dataKey="importance_pct"
                      position="right"
                      formatter={(v: number) => `${v}%`}
                      style={{ fill: '#cbd5e1', fontSize: 11, fontWeight: 700 }}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Fearless Tax Formula Card */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3">
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-bold text-amber-300">Fearless Tax Scoring Logic</span>
              <span className="text-[10px] font-mono text-slate-400">H(g) = max(0.35, (6 - g) / 5)</span>
            </div>
            <div className="bg-[#0B0F19] border border-[#334155]/70 rounded-lg px-3 py-2 font-mono text-xs text-[#00AEEF] tracking-tight mb-2.5">
              Composite = α × norm(WinDelta) + (1 − α) × norm(FearlessTax)
            </div>
            <ul className="space-y-1 text-[11px] text-slate-300 list-disc pl-4">
              {data.fearless_tax_notes.map((note, idx) => (
                <li key={idx}>{formatMathNote(note)}</li>
              ))}
            </ul>
          </div>

          {/* GRID Telemetry Import Adapter */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3 flex flex-col gap-2">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <div>
                <div className="text-xs font-bold text-white">Live Match / GRID Telemetry Adapter</div>
                <p className="text-[11px] text-slate-400">
                  Ingest a GRID-formatted match JSON via <code className="text-[#00AEEF]">POST /api/data/import-match</code> to recalibrate{' '}
                  <strong className="text-slate-200">{targetTeamId}</strong> scouting live.
                </p>
              </div>
              <button
                type="button"
                onClick={() => void handleLoadSampleGrid()}
                disabled={importing}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-[#0B0F19] text-xs font-bold transition disabled:opacity-50 shadow-sm shadow-[#00AEEF]/25"
              >
                <UploadCloud className="w-3.5 h-3.5" />
                <span>{importing ? 'Importing...' : 'Load Sample GRID Match'}</span>
              </button>
            </div>
            {importMsg && (
              <div className="flex items-center gap-2 text-xs text-emerald-200 bg-emerald-500/15 border border-emerald-500/40 rounded-lg px-3 py-2 font-medium">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>{importMsg}</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
