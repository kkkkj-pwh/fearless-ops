import React, { useState } from 'react';
import { CheckCircle2, Code2, Cpu, Database, UploadCloud, X } from 'lucide-react';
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
  const [showCustomJson, setShowCustomJson] = useState(false);
  const [customJson, setCustomJson] = useState(
    JSON.stringify(
      {
        match_id: 'GRID-HOLDOUT-CUSTOM-01',
        team_id: targetTeamId,
        opponent_team_id: targetTeamId === 'FLY' ? 'C9' : 'FLY',
        gd15: 1420,
        first_blood: true,
        voidgrubs_secured: 4,
        dragons_secured: 1,
        lane_resource_tilt: { top: 0.39, mid: 0.35, bot: 0.26 },
      },
      null,
      2
    )
  );

  if (!data) return null;

  const baseAbl = data.ablation?.baseline_meta_plus_side;
  const fullAbl = data.ablation?.full_model_with_mastery_comp_fearless;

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
        `Imported ${res.match_id} for ${res.team_id} — Scouting sample recalibrated to n=${res.updated_scouting.sample_games} (Avg GD@15: ${res.updated_scouting.metrics_0_15.gd15 >= 0 ? '+' : ''}${res.updated_scouting.metrics_0_15.gd15}).`
      );
    } catch (err) {
      setImportMsg(err instanceof Error ? err.message : 'GRID import failed');
    } finally {
      setImporting(false);
    }
  };

  const handleImportCustomJson = async () => {
    setImporting(true);
    setImportMsg(null);
    try {
      const parsed = JSON.parse(customJson);
      const res = await api.importGridMatch(parsed);
      const meta = await api.getTransparency();
      onImported(res.updated_scouting, meta, res.match_id);
      setImportMsg(
        `Imported custom JSON ${res.match_id} for ${res.team_id} — Scouting sample updated to n=${res.updated_scouting.sample_games}.`
      );
    } catch (err) {
      setImportMsg(err instanceof Error ? err.message : 'Invalid GRID JSON payload');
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
      <div className="bg-[#131B2E] border border-[#1E293B] rounded-xl w-full max-w-3xl max-h-[88vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-4 py-3 border-b border-[#1E293B] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#00AEEF]/15 border border-[#00AEEF]/35 flex items-center justify-center">
              <Cpu className="w-4 h-4 text-[#00AEEF]" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white">Model &amp; Data Transparency (Real GRID v2.0)</h3>
              <p className="text-[11px] text-slate-400">
                Chronological 80/20 Holdout Backtest · Standardized ML Feature Weights · Live GRID Ingestion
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
        <div className="p-4 overflow-y-auto flex flex-col gap-3 bg-[#0B0F19]">
          {/* Source & Corpus KPIs */}
          <div className="grid grid-cols-3 gap-2">
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="text-[10px] uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <Database className="w-3 h-3 text-[#00AEEF]" /> GRID Pro Corpus
              </div>
              <div className="text-xs font-bold text-white tabular-nums mt-1">
                {data.total_grid_series} Series · {data.total_grid_games.toLocaleString()} Games
              </div>
            </div>
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">Tracked Rosters</div>
              <div className="text-xs font-bold text-emerald-400 tabular-nums mt-1">
                {data.teams_count} Pro Teams · {data.players_count} Players
              </div>
            </div>
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">DDragon Patch</div>
              <div className="text-xs font-bold text-[#00AEEF] tabular-nums mt-1">
                Patch {data.patch_version} ({data.champions_count} champs)
              </div>
            </div>
          </div>

          {/* 3-Tier Honest Time-Split Holdout Ablation Table */}
          {data.ablation_tiers && data.ablation_tiers.length > 0 ? (
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3">
              <div className="flex items-center justify-between gap-2 mb-1.5 flex-wrap">
                <span className="text-xs font-bold text-white">
                  3-Tier Chronological Holdout Ablation (Train: {data.train_games} / Test: {data.test_games} Games)
                </span>
                <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 tabular-nums">
                  B={data.bootstrap_samples ?? 100} Bootstrap 95% CI
                </span>
              </div>
              <div className="overflow-x-auto rounded-md border border-[#1E293B] bg-[#0B0F19]">
                <table className="w-full text-left border-collapse text-[11px] tabular-nums">
                  <thead>
                    <tr className="border-b border-[#1E293B] bg-[#1B253B]/70 text-[10px] uppercase text-slate-300">
                      <th className="px-2.5 py-1.5">Tier / Feature Set</th>
                      <th className="px-2.5 py-1.5">ROC-AUC</th>
                      <th className="px-2.5 py-1.5">Δ AUC</th>
                      <th className="px-2.5 py-1.5">Brier</th>
                      <th className="px-2.5 py-1.5">Log-Loss</th>
                      <th className="px-2.5 py-1.5">Acc</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.ablation_tiers.map((t, idx) => {
                      const isDeployed = idx === data.ablation_tiers!.length - 1;
                      return (
                        <tr
                          key={t.tier}
                          className={`border-b border-[#1E293B]/60 last:border-b-0 ${
                            isDeployed ? 'bg-[#00AEEF]/10 text-white font-semibold' : 'text-slate-300'
                          }`}
                        >
                          <td className="px-2.5 py-1.5">
                            <div className={isDeployed ? 'text-[#00AEEF] font-bold' : 'font-semibold text-slate-200'}>
                              {t.tier}
                            </div>
                            <div className="text-[9.5px] text-slate-400 font-normal">{t.features}</div>
                          </td>
                          <td className={`px-2.5 py-1.5 ${isDeployed ? 'text-emerald-400 font-bold' : ''}`}>
                            {t.roc_auc.toFixed(4)}
                          </td>
                          <td className="px-2.5 py-1.5 text-emerald-300">
                            {t.auc_vs_baseline > 0 ? `+${t.auc_vs_baseline.toFixed(4)}` : '—'}
                          </td>
                          <td className="px-2.5 py-1.5">{t.brier_score.toFixed(4)}</td>
                          <td className="px-2.5 py-1.5">{t.log_loss.toFixed(4)}</td>
                          <td className="px-2.5 py-1.5">{(t.accuracy * 100).toFixed(1)}%</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              {data.methodology_note && (
                <p className="text-[10.5px] text-slate-400 mt-1.5 leading-relaxed">{data.methodology_note}</p>
              )}
              <p className="text-[10px] text-slate-500 mt-1">
                Bootstrap 95% CI (B={data.bootstrap_samples ?? 100}, 3σ z-winsorized); wider bands in Game 5 reflect sparser 40-lock sample support.
              </p>
            </div>
          ) : baseAbl && fullAbl ? (
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3 text-xs text-slate-300">
              Holdout ROC-AUC: {fullAbl.roc_auc.toFixed(4)}
            </div>
          ) : null}

          {/* Win Model Feature Importance Chart */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-bold text-white">Standardized ML Feature Weights</span>
              <span className="text-[10px] text-slate-400">Normalized Contribution (%)</span>
            </div>
            <div className="h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.feature_weights}
                  layout="vertical"
                  margin={{ top: 2, right: 42, left: 6, bottom: 2 }}
                >
                  <XAxis type="number" domain={[0, 50]} hide />
                  <YAxis
                    type="category"
                    dataKey="feature"
                    width={195}
                    tick={{ fill: '#cbd5e1', fontSize: 10.5, fontWeight: 500 }}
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
            <div className="bg-[#0B0F19] border border-[#334155]/70 rounded-lg px-3 py-1.5 font-mono text-xs text-[#00AEEF] tracking-tight mb-2">
              Composite = α × norm(WinDelta) + (1 − α) × norm(FearlessTax)
            </div>
            <ul className="space-y-1 text-[11px] text-slate-300 list-disc pl-4">
              {data.fearless_tax_notes.map((note, idx) => (
                <li key={idx}>{formatMathNote(note)}</li>
              ))}
            </ul>
          </div>

          {/* GRID Telemetry Import Adapter (One-Click + Custom JSON Paste) */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3 flex flex-col gap-2">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <div>
                <div className="text-xs font-bold text-white">Live Match / GRID Telemetry Adapter (Idempotent)</div>
                <p className="text-[11px] text-slate-400">
                  Ingest a GRID holdout match JSON into memory via <code className="text-[#00AEEF]">POST /api/data/import-match</code> for{' '}
                  <strong className="text-slate-200">{targetTeamId}</strong>.
                </p>
              </div>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setShowCustomJson((v) => !v)}
                  className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#1B253B] hover:bg-[#24324e] border border-[#1E293B] text-slate-200 text-xs font-semibold transition"
                >
                  <Code2 className="w-3.5 h-3.5" />
                  <span>{showCustomJson ? 'Hide JSON' : 'Paste JSON'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => void handleLoadSampleGrid()}
                  disabled={importing}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-[#0B0F19] text-xs font-bold transition disabled:opacity-50"
                >
                  <UploadCloud className="w-3.5 h-3.5" />
                  <span>{importing ? 'Importing...' : 'Load Sample GRID Match'}</span>
                </button>
              </div>
            </div>

            {showCustomJson && (
              <div className="flex flex-col gap-1.5">
                <textarea
                  value={customJson}
                  onChange={(e) => setCustomJson(e.target.value)}
                  rows={6}
                  className="w-full bg-[#0B0F19] border border-[#1E293B] rounded-lg p-2 font-mono text-[11px] text-slate-200 focus:outline-none focus:border-[#00AEEF]"
                />
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => void handleImportCustomJson()}
                    disabled={importing}
                    className="px-3 py-1 rounded-md bg-emerald-500 hover:bg-emerald-400 text-[#0B0F19] text-xs font-bold transition disabled:opacity-50"
                  >
                    Import Custom JSON
                  </button>
                </div>
              </div>
            )}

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
