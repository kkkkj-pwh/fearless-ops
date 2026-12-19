import React from 'react';
import { History, Sparkles, X } from 'lucide-react';
import type { AuditProPickResponse, Champion } from '../types/api';
import { ChampionAvatar } from './ChampionAvatar';

interface AuditProPickModalProps {
  audit: AuditProPickResponse | null;
  championMap: Record<string, Champion>;
  onClose: () => void;
}

export const AuditProPickModal: React.FC<AuditProPickModalProps> = ({ audit, championMap, onClose }) => {
  if (!audit) return null;

  const actualChamp = championMap[audit.actual_pick];
  const recChamp = championMap[audit.recommended_pick];
  const isLoss = audit.actual_outcome === 'LOSS';

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Audit Actual Pro Pick"
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div className="bg-[#131B2E] border border-[#1E293B] rounded-xl w-full max-w-xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-4 py-3 border-b border-[#1E293B] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-amber-500/15 border border-amber-400/40 flex items-center justify-center">
              <History className="w-4 h-4 text-amber-300" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white">Audit Actual Pro Pick</h3>
              <p className="text-[11px] text-slate-400">
                {audit.event} · GRID Series <span className="font-mono text-slate-300">#{audit.series_id}</span>
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close audit modal"
            className="p-1.5 rounded-lg hover:bg-[#1B253B] text-slate-400 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="p-4 bg-[#0B0F19] flex flex-col gap-3">
          {/* Side-by-Side Comparison */}
          <div className="grid grid-cols-2 gap-3">
            {/* Actual Pro Pick */}
            <div
              className={`rounded-lg p-3 border ${
                isLoss ? 'bg-red-500/10 border-red-500/40' : 'bg-emerald-500/10 border-emerald-500/40'
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-300">
                  Actual {audit.acting_side.toUpperCase()} B1 ({audit.acting_team_id})
                </span>
                <span
                  className={`text-[9.5px] font-extrabold px-1.5 py-0.5 rounded ${
                    isLoss ? 'bg-red-500 text-white' : 'bg-emerald-500 text-[#0B0F19]'
                  }`}
                >
                  {audit.actual_outcome}
                </span>
              </div>
              <div className="flex items-center gap-2.5">
                <ChampionAvatar
                  championId={audit.actual_pick}
                  name={audit.actual_pick_name}
                  iconUrl={actualChamp?.icon_url}
                  size="lg"
                />
                <div>
                  <div className="text-sm font-extrabold text-white">{audit.actual_pick_name}</div>
                  <div className="text-[11px] text-slate-400 tabular-nums mt-0.5">
                    WinΔ{' '}
                    <span className="text-slate-200 font-semibold">
                      {audit.actual_win_delta >= 0 ? '+' : ''}
                      {(audit.actual_win_delta * 100).toFixed(1)}%
                    </span>{' '}
                    · Tax <span className="text-amber-300 font-semibold">{Math.round(audit.actual_fearless_tax * 100)}</span>
                  </div>
                </div>
              </div>
            </div>

            {/* FearlessOps Top-1 */}
            <div className="rounded-lg p-3 border bg-[#00AEEF]/10 border-[#00AEEF]/45">
              <div className="flex items-center justify-between mb-2">
                <span className="text-[10px] font-bold uppercase tracking-wider text-[#00AEEF] flex items-center gap-1">
                  <Sparkles className="w-3 h-3" />
                  FearlessOps Top-1
                </span>
                <span className="text-[9.5px] font-extrabold px-1.5 py-0.5 rounded bg-[#00AEEF] text-[#0B0F19]">
                  {audit.matched_top_pick ? 'ALIGNED' : 'AI EDGE'}
                </span>
              </div>
              <div className="flex items-center gap-2.5">
                <ChampionAvatar
                  championId={audit.recommended_pick}
                  name={audit.recommended_pick_name}
                  iconUrl={recChamp?.icon_url}
                  size="lg"
                />
                <div>
                  <div className="text-sm font-extrabold text-white">{audit.recommended_pick_name}</div>
                  <div className="text-[11px] text-slate-400 tabular-nums mt-0.5">
                    WinΔ{' '}
                    <span className="text-emerald-400 font-semibold">
                      {audit.recommended_win_delta >= 0 ? '+' : ''}
                      {(audit.recommended_win_delta * 100).toFixed(1)}%
                    </span>{' '}
                    · Tax{' '}
                    <span className="text-amber-300 font-semibold">
                      {Math.round(audit.recommended_fearless_tax * 100)}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Delta KPI Strip */}
          <div className="grid grid-cols-2 gap-2">
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg px-3 py-2 flex items-center justify-between">
              <span className="text-[11px] text-slate-400">Win Prob Delta (AI vs. Pro)</span>
              <span
                className={`text-sm font-extrabold tabular-nums ${
                  audit.win_prob_delta >= 0 ? 'text-emerald-400' : 'text-amber-300'
                }`}
              >
                {audit.win_prob_delta >= 0 ? '+' : ''}
                {(audit.win_prob_delta * 100).toFixed(1)}%
              </span>
            </div>
            <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg px-3 py-2 flex items-center justify-between">
              <span className="text-[11px] text-slate-400">Fearless Tax Delta (AI vs. Pro)</span>
              <span
                className={`text-sm font-extrabold tabular-nums ${
                  audit.fearless_tax_delta >= 0 ? 'text-amber-300' : 'text-slate-300'
                }`}
              >
                {audit.fearless_tax_delta >= 0 ? '+' : ''}
                {Math.round(audit.fearless_tax_delta * 100)}
              </span>
            </div>
          </div>

          {/* Post-Mortem Verdict */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3 text-xs leading-relaxed text-slate-200">
            <div className="text-[10px] font-bold uppercase tracking-wider text-amber-300 mb-1">
              Coach Post-Mortem Verdict
            </div>
            {audit.verdict}
          </div>
        </div>
      </div>
    </div>
  );
};
