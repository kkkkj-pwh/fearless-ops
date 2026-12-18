import React, { useMemo, useState } from 'react';
import { AlertTriangle, Check, Copy, Download, FileText, Printer, ShieldAlert, Sparkles, X } from 'lucide-react';
import type { BriefExportResponse } from '../types/api';

interface BriefModalProps {
  brief: BriefExportResponse | null;
  onClose: () => void;
  onCopied?: () => void;
}

interface ParsedSection {
  heading: string;
  bullets: string[];
  numbered: string[];
  tableHeaders: string[];
  tableRows: string[][];
}

function parseTableCells(line: string): string[] {
  return line
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((c) => c.trim());
}

function parseBriefMarkdown(md: string): ParsedSection[] {
  const sections: ParsedSection[] = [];
  let current: ParsedSection | null = null;

  for (const rawLine of md.split('\n')) {
    const line = rawLine.trim();
    if (!line || line.startsWith('# ')) continue;
    if (line.startsWith('## ')) {
      current = {
        heading: line.replace(/^##\s+/, ''),
        bullets: [],
        numbered: [],
        tableHeaders: [],
        tableRows: [],
      };
      sections.push(current);
    } else if (current) {
      if (line.startsWith('|') && line.endsWith('|')) {
        const cells = parseTableCells(line);
        const isSeparator = cells.every((c) => /^:?-{2,}:?$/.test(c));
        if (isSeparator) continue;
        if (current.tableHeaders.length === 0) {
          current.tableHeaders = cells;
        } else {
          current.tableRows.push(cells);
        }
      } else if (/^\d+\.\s+/.test(line)) {
        current.numbered.push(line.replace(/^\d+\.\s+/, ''));
      } else if (line.startsWith('- ')) {
        current.bullets.push(line.replace(/^-\s+/, ''));
      }
    }
  }
  return sections;
}

function cleanInlineMarkdown(text: string): string {
  return text
    .replace(/\*\*/g, '')
    .replace(/`/g, '')
    .replace(/\[(CRITICAL|WATCHLIST)\]\s*(CRITICAL|WATCHLIST)\s+POOL DEPLETION:\s*/gi, '$1 POOL DEPLETION: ');
}

export const BriefModal: React.FC<BriefModalProps> = ({ brief, onClose, onCopied }) => {
  const [copied, setCopied] = useState(false);

  const sections = useMemo(() => (brief ? parseBriefMarkdown(brief.markdown) : []), [brief]);

  if (!brief) return null;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(brief.markdown);
    setCopied(true);
    onCopied?.();
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownload = () => {
    const blob = new Blob([brief.markdown], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `fearlessops-brief-game-${brief.summary.current_game}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Export Tactical Brief"
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div className="bg-[#131B2E] border border-[#1E293B] rounded-xl w-full max-w-3xl max-h-[86vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-4 py-3 border-b border-[#1E293B] flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-[#00AEEF]/15 border border-[#00AEEF]/35 flex items-center justify-center shrink-0">
              <FileText className="w-4 h-4 text-[#00AEEF]" />
            </div>
            <div className="min-w-0">
              <h3 className="text-sm font-bold text-white truncate">{brief.title}</h3>
              <p className="text-[11px] text-slate-400 tabular-nums">
                Coach-ready Match Prep Brief · Game {brief.summary.current_game} · {brief.summary.fearless_locked_count}{' '}
                Fearless Locked · {brief.summary.alert_count} Pool Alerts
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-[#1B253B] text-slate-400 hover:text-white shrink-0"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Structured Coach Brief Body */}
        <div id="tactical-brief-print" className="p-4 overflow-y-auto flex-1 bg-[#0B0F19] flex flex-col gap-3">
          {/* Summary KPI Strip */}
          <div className="grid grid-cols-4 gap-2">
            <div className="print-card bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="print-muted text-[10px] uppercase tracking-wider text-slate-400">Matchup</div>
              <div className="text-xs font-bold text-white mt-0.5">
                {brief.summary.blue_team_id} vs. {brief.summary.red_team_id}
              </div>
            </div>
            <div className="print-card bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="print-muted text-[10px] uppercase tracking-wider text-slate-400">BO5 Game</div>
              <div className="text-xs font-bold text-[#00AEEF] tabular-nums mt-0.5">
                Game {brief.summary.current_game}
              </div>
            </div>
            <div className="print-card bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="print-muted text-[10px] uppercase tracking-wider text-slate-400">Fearless Locked</div>
              <div className="text-xs font-bold text-amber-300 tabular-nums mt-0.5">
                {brief.summary.fearless_locked_count} Champions
              </div>
            </div>
            <div className="print-card bg-[#131B2E] border border-[#1E293B] rounded-lg p-2.5">
              <div className="print-muted text-[10px] uppercase tracking-wider text-slate-400">Active Alerts</div>
              <div className="text-xs font-bold text-red-400 tabular-nums mt-0.5">
                {brief.summary.alert_count} Pool Warnings
              </div>
            </div>
          </div>

          {/* Rendered Sections */}
          {sections.map((sec, sIdx) => {
            const isAlertSec = sec.heading.toLowerCase().includes('depletion');
            const isRecSec = sec.heading.toLowerCase().includes('recommend');
            const isScoutSec = sec.heading.toLowerCase().includes('scouting');
            return (
              <section
                key={sIdx}
                className="print-card bg-[#131B2E] border border-[#1E293B] rounded-lg p-3 flex flex-col gap-2"
              >
                <div className="flex items-center gap-1.5 border-b border-[#1E293B] pb-1.5">
                  {isAlertSec ? (
                    <AlertTriangle className="w-3.5 h-3.5 text-red-400 shrink-0" />
                  ) : isRecSec ? (
                    <Sparkles className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
                  ) : isScoutSec ? (
                    <ShieldAlert className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                  ) : (
                    <FileText className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
                  )}
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-100">{sec.heading}</h4>
                </div>

                {sec.bullets.length > 0 && (
                  <ul className="space-y-1.5">
                    {sec.bullets.map((b, bIdx) => {
                      const cleaned = cleanInlineMarkdown(b);
                      const isCritical = cleaned.includes('CRITICAL');
                      const isWatchlist = cleaned.includes('WATCHLIST');
                      if (isAlertSec && (isCritical || isWatchlist)) {
                        return (
                          <li
                            key={bIdx}
                            className={`text-xs px-2.5 py-1.5 rounded-md border flex items-center gap-2 ${
                              isCritical
                                ? 'bg-red-500/10 border-red-500/35 text-red-200'
                                : 'bg-amber-500/10 border-amber-500/30 text-amber-200'
                            }`}
                          >
                            <span
                              className={`text-[9px] font-extrabold px-1.5 py-0.5 rounded shrink-0 ${
                                isCritical ? 'bg-red-500 text-white' : 'bg-amber-500 text-[#0B0F19]'
                              }`}
                            >
                              {isCritical ? 'CRITICAL' : 'WATCHLIST'}
                            </span>
                            <span>{cleaned.replace(/^(CRITICAL|WATCHLIST)\s+POOL DEPLETION:\s*/i, '')}</span>
                          </li>
                        );
                      }
                      const colonIdx = cleaned.indexOf(':');
                      return (
                        <li key={bIdx} className="text-xs text-slate-200 leading-relaxed">
                          {colonIdx > 0 && colonIdx < 42 ? (
                            <>
                              <span className="font-semibold text-slate-100">{cleaned.slice(0, colonIdx + 1)}</span>
                              <span className="text-slate-300">{cleaned.slice(colonIdx + 1)}</span>
                            </>
                          ) : (
                            cleaned
                          )}
                        </li>
                      );
                    })}
                  </ul>
                )}

                {sec.numbered.length > 0 && (
                  <ol className="space-y-1.5">
                    {sec.numbered.map((item, nIdx) => (
                      <li
                        key={nIdx}
                        className="text-xs text-slate-200 leading-relaxed bg-[#0B0F19]/80 border border-[#1E293B] rounded-md px-2.5 py-1.5 flex gap-2"
                      >
                        <span className="w-4 h-4 rounded bg-[#00AEEF]/15 text-[#00AEEF] font-bold text-[10px] flex items-center justify-center shrink-0 mt-0.5 tabular-nums">
                          {nIdx + 1}
                        </span>
                        <span>{cleanInlineMarkdown(item)}</span>
                      </li>
                    ))}
                  </ol>
                )}

                {sec.tableHeaders.length > 0 && (
                  <div className="overflow-x-auto rounded-md border border-[#1E293B] bg-[#0B0F19]/80">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="border-b border-[#1E293B] bg-[#1B253B]/70">
                          {sec.tableHeaders.map((header, hIdx) => (
                            <th
                              key={hIdx}
                              className={`px-2.5 py-1.5 font-bold uppercase tracking-wider text-[10px] ${
                                header.toLowerCase().includes('blue')
                                  ? 'text-blue-300'
                                  : header.toLowerCase().includes('red')
                                  ? 'text-red-300'
                                  : 'text-slate-300'
                              }`}
                            >
                              {header}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {sec.tableRows.length === 0 ? (
                          <tr>
                            <td colSpan={sec.tableHeaders.length} className="px-2.5 py-2 text-slate-400">
                              No completed games locked yet.
                            </td>
                          </tr>
                        ) : (
                          sec.tableRows.map((row, rIdx) => (
                            <tr key={rIdx} className="border-b border-[#1E293B]/60 last:border-b-0">
                              {row.map((cell, cIdx) => (
                                <td
                                  key={cIdx}
                                  className={`px-2.5 py-1.5 ${
                                    cIdx === 0
                                      ? 'font-bold text-[#00AEEF] whitespace-nowrap tabular-nums'
                                      : 'text-slate-200'
                                  }`}
                                >
                                  {cleanInlineMarkdown(cell)}
                                </td>
                              ))}
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            );
          })}
        </div>

        {/* Footer Actions */}
        <div className="px-4 py-3 border-t border-[#1E293B] flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={() => void handleCopy()}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1B253B] hover:bg-[#253352] border border-[#1E293B] text-xs font-semibold text-slate-100 transition"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? 'Copied Markdown' : 'Copy Markdown'}</span>
          </button>
          <button
            type="button"
            onClick={handleDownload}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1B253B] hover:bg-[#253352] border border-[#1E293B] text-xs font-semibold text-slate-100 transition"
          >
            <Download className="w-3.5 h-3.5 text-[#00AEEF]" />
            <span>Download .md</span>
          </button>
          <button
            type="button"
            onClick={handlePrint}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-xs font-bold text-[#0B0F19] transition"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print / Save PDF</span>
          </button>
        </div>
      </div>
    </div>
  );
};
