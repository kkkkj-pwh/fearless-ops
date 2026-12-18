import React from 'react';
import { ArrowLeftRight, Cpu, FileText, Shield, Zap } from 'lucide-react';
import type { PreviousGame, TeamWithRoster } from '../types/api';

interface TopCommandBarProps {
  teams: TeamWithRoster[];
  blueTeamId: string;
  redTeamId: string;
  currentGame: number;
  previousGames: PreviousGame[];
  onChangeBlueTeam: (teamId: string) => void;
  onChangeRedTeam: (teamId: string) => void;
  onSwapSides: () => void;
  onSelectGame: (gameNum: number) => void;
  onLoadInstantDemo: () => void;
  onExportBrief: () => void;
  onOpenTransparency: () => void;
  isExportingBrief: boolean;
}

export const TopCommandBar: React.FC<TopCommandBarProps> = ({
  teams,
  blueTeamId,
  redTeamId,
  currentGame,
  previousGames,
  onChangeBlueTeam,
  onChangeRedTeam,
  onSwapSides,
  onSelectGame,
  onLoadInstantDemo,
  onExportBrief,
  onOpenTransparency,
  isExportingBrief,
}) => {
  const lockedGameNumbers = new Set(previousGames.map((g) => g.game_number));

  return (
    <header className="h-14 shrink-0 bg-[#131B2E] border-b border-[#1E293B] px-3.5 flex items-center justify-between gap-2 whitespace-nowrap overflow-hidden">
      {/* Left: Brand */}
      <div className="flex items-center gap-2.5 shrink-0">
        <div className="w-8 h-8 rounded-lg bg-[#00AEEF]/15 border border-[#00AEEF]/40 flex items-center justify-center">
          <Shield className="w-4 h-4 text-[#00AEEF]" />
        </div>
        <div className="leading-tight">
          <div className="flex items-center gap-1.5">
            <span className="font-bold tracking-tight text-white text-sm">FearlessOps</span>
            <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded bg-[#00AEEF]/15 text-[#00AEEF] border border-[#00AEEF]/30">
              BO5
            </span>
          </div>
          <p className="text-[10.5px] text-slate-400">Fearless Draft &amp; Macro Workbench</p>
        </div>
      </div>

      {/* Center: Team selectors, Swap Sides, BO5 Stepper */}
      <div className="flex items-center gap-2 shrink-0">
        <div className="flex items-center gap-1.5 bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2.5 py-1">
          <span className="w-2 h-2 rounded-full bg-[#3B82F6] shrink-0" />
          <select
            aria-label="Blue Side Team"
            value={blueTeamId}
            onChange={(e) => onChangeBlueTeam(e.target.value)}
            className="bg-transparent text-xs font-semibold text-blue-300 focus:outline-none cursor-pointer pr-1"
          >
            {teams.map((t) => (
              <option key={t.id} value={t.id} className="bg-[#131B2E] text-slate-100">
                {t.short_name} · {t.name}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={onSwapSides}
            title="Swap Blue / Red Sides"
            className="mx-0.5 p-1 rounded hover:bg-[#1B253B] text-slate-400 hover:text-white transition"
          >
            <ArrowLeftRight className="w-3.5 h-3.5" />
          </button>

          <span className="w-2 h-2 rounded-full bg-[#EF4444] shrink-0" />
          <select
            aria-label="Red Side Team"
            value={redTeamId}
            onChange={(e) => onChangeRedTeam(e.target.value)}
            className="bg-transparent text-xs font-semibold text-red-300 focus:outline-none cursor-pointer pr-1"
          >
            {teams.map((t) => (
              <option key={t.id} value={t.id} className="bg-[#131B2E] text-slate-100">
                {t.short_name} · {t.name}
              </option>
            ))}
          </select>
        </div>

        {/* Game 1 - 5 Stepper */}
        <div className="flex items-center gap-0.5 bg-[#0B0F19] border border-[#1E293B] rounded-lg p-1">
          {[1, 2, 3, 4, 5].map((gNum) => {
            const isCurrent = gNum === currentGame;
            const isLocked = lockedGameNumbers.has(gNum) && gNum < currentGame;
            return (
              <button
                key={gNum}
                type="button"
                onClick={() => onSelectGame(gNum)}
                className={`px-2 py-0.5 rounded text-[11px] font-semibold tabular-nums transition ${
                  isCurrent
                    ? 'bg-[#00AEEF] text-[#0B0F19] font-bold shadow-sm shadow-[#00AEEF]/30'
                    : isLocked
                    ? 'bg-[#1B253B] text-emerald-300/90 hover:text-white'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
              >
                G{gNum}
                {isLocked ? ' ✓' : ''}
              </button>
            );
          })}
        </div>
      </div>

      {/* Right: Primary Instant Demo + Secondary Export Brief + Subtle Model & Data */}
      <div className="flex items-center gap-2 shrink-0">
        <button
          type="button"
          onClick={onLoadInstantDemo}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-[#0B0F19] font-bold text-xs transition shadow-sm shadow-[#00AEEF]/30"
        >
          <Zap className="w-3.5 h-3.5 fill-current shrink-0" />
          <span>Instant Demo: C9 vs FLY (G3)</span>
        </button>

        <button
          type="button"
          onClick={onExportBrief}
          disabled={isExportingBrief}
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[#1B253B]/70 hover:bg-[#24324e] border border-[#00AEEF]/40 text-slate-100 font-semibold text-xs transition disabled:opacity-50"
        >
          <FileText className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
          <span>{isExportingBrief ? 'Exporting...' : 'Export Tactical Brief'}</span>
        </button>

        <button
          type="button"
          onClick={onOpenTransparency}
          title="Inspect ML Model Feature Weights & GRID Data Import"
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-transparent hover:bg-[#1B253B] border border-[#1E293B] text-slate-400 hover:text-slate-100 font-medium text-xs transition"
        >
          <Cpu className="w-3.5 h-3.5 shrink-0" />
          <span>Model &amp; Data</span>
        </button>
      </div>
    </header>
  );
};
