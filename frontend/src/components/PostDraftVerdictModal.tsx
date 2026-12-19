import React from 'react';
import { Award, Compass, FileText, Sparkles, X } from 'lucide-react';
import type { DraftVerdict } from '../types/api';

interface PostDraftVerdictModalProps {
  verdict: DraftVerdict | null;
  onClose: () => void;
  onExportBrief: () => void;
}

const GRADE_STYLES: Record<DraftVerdict['grade'], string> = {
  S: 'bg-gradient-to-br from-[#00AEEF] to-emerald-400 text-[#0B0F19] shadow-lg shadow-[#00AEEF]/30',
  A: 'bg-gradient-to-br from-emerald-400 to-teal-500 text-[#0B0F19] shadow-lg shadow-emerald-500/25',
  B: 'bg-gradient-to-br from-amber-400 to-orange-500 text-[#0B0F19] shadow-lg shadow-amber-500/20',
  C: 'bg-gradient-to-br from-red-500 to-rose-600 text-white shadow-lg shadow-red-500/25',
};

export const PostDraftVerdictModal: React.FC<PostDraftVerdictModalProps> = ({
  verdict,
  onClose,
  onExportBrief,
}) => {
  if (!verdict) return null;

  const winPct = (verdict.final_win_prob * 100).toFixed(1);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Post-Draft Verdict"
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div className="bg-[#131B2E] border border-[#1E293B] rounded-xl w-full max-w-xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-4 py-3 border-b border-[#1E293B] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Award className="w-4 h-4 text-[#00AEEF]" />
            <div>
              <h3 className="text-sm font-bold text-white">Post-Draft Verdict (20/20 Complete)</h3>
              <p className="text-[11px] text-slate-400">
                Coached Perspective: <strong className="text-slate-200">{verdict.coached_team_id}</strong> (
                {verdict.coached_side.toUpperCase()} Side)
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close verdict modal"
            className="p-1.5 rounded-lg hover:bg-[#1B253B] text-slate-400 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="p-4 bg-[#0B0F19] flex flex-col gap-3">
          {/* Grade + Final Win Prob ± 95% CI */}
          <div className="flex items-center gap-4 bg-[#131B2E] border border-[#1E293B] rounded-xl p-3.5">
            <div
              className={`w-16 h-16 rounded-xl flex flex-col items-center justify-center shrink-0 ${
                GRADE_STYLES[verdict.grade]
              }`}
            >
              <span className="text-[9px] font-extrabold uppercase tracking-wider opacity-80">GRADE</span>
              <span className="text-3xl font-black leading-none">{verdict.grade}</span>
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">
                Projected Win Probability (95% Bootstrap CI)
              </div>
              <div className="text-2xl font-extrabold tabular-nums text-white mt-0.5">
                {winPct}%{' '}
                <span className="text-sm font-bold text-[#00AEEF]">± {verdict.margin_of_error.toFixed(1)}%</span>
              </div>
              <p className="text-[11.5px] text-slate-300 mt-1 leading-snug">{verdict.key_advantage}</p>
            </div>
          </div>

          {/* Top 3 Attribution Drivers */}
          <div className="bg-[#131B2E] border border-[#1E293B] rounded-lg p-3">
            <div className="flex items-center gap-1.5 text-[10.5px] font-bold uppercase tracking-wider text-slate-300 mb-2">
              <Sparkles className="w-3.5 h-3.5 text-[#00AEEF]" />
              <span>Top 3 Win Probability Drivers</span>
            </div>
            <div className="flex flex-col gap-1.5">
              {verdict.top_drivers.map((d) => (
                <div
                  key={d.key}
                  className="flex items-center justify-between gap-2 bg-[#0B0F19] border border-[#1E293B] rounded-md px-2.5 py-1.5 text-xs"
                >
                  <div className="min-w-0">
                    <span className="font-semibold text-slate-100">{d.label}</span>
                    <span className="text-[11px] text-slate-400 ml-2">{d.detail}</span>
                  </div>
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
          </div>

          {/* 0-15m Win Condition */}
          <div className="bg-[#131B2E] border border-[#00AEEF]/35 rounded-lg p-3">
            <div className="flex items-center gap-1.5 text-[10.5px] font-bold uppercase tracking-wider text-[#00AEEF] mb-1">
              <Compass className="w-3.5 h-3.5" />
              <span>0–15m Map Win Condition</span>
            </div>
            <p className="text-xs text-slate-200 leading-relaxed">{verdict.win_condition}</p>
          </div>
        </div>

        {/* Footer */}
        <div className="px-4 py-3 border-t border-[#1E293B] flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-3 py-1.5 rounded-lg bg-[#1B253B] hover:bg-[#24324e] border border-[#1E293B] text-xs font-semibold text-slate-200 transition"
          >
            Review Board
          </button>
          <button
            type="button"
            onClick={() => {
              onClose();
              onExportBrief();
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-xs font-bold text-[#0B0F19] transition"
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Export Tactical Brief</span>
          </button>
        </div>
      </div>
    </div>
  );
};
