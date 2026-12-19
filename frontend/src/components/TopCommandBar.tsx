import React from 'react';
import { ArrowLeftRight, Bot, Cpu, FileText, History, Play, Shield, Zap } from 'lucide-react';
import type { PreviousGame, RealBO5Scenario, TeamWithRoster } from '../types/api';

interface TopCommandBarProps {
  teams: TeamWithRoster[];
  scenarios: RealBO5Scenario[];
  activeScenarioId: string | null;
  blueTeamId: string;
  redTeamId: string;
  currentGame: number;
  previousGames: PreviousGame[];
  ghostMode: boolean;
  coachedTeamId: string;
  isGhostThinking: boolean;
  isDraftComplete: boolean;
  onSelectScenario: (scenarioId: string) => void;
  onChangeBlueTeam: (teamId: string) => void;
  onChangeRedTeam: (teamId: string) => void;
  onSwapSides: () => void;
  onSelectGame: (gameNum: number) => void;
  onToggleGhostMode: () => void;
  onToggleCoachedTeam: () => void;
  onTriggerGhostStep: () => void;
  onOpenAuditProPick: () => void;
  onLoadInstantDemo: () => void;
  onExportBrief: () => void;
  onOpenTransparency: () => void;
  isExportingBrief: boolean;
  isAuditing: boolean;
}

export const TopCommandBar: React.FC<TopCommandBarProps> = ({
  teams,
  scenarios,
  activeScenarioId,
  blueTeamId,
  redTeamId,
  currentGame,
  previousGames,
  ghostMode,
  coachedTeamId,
  isGhostThinking,
  isDraftComplete,
  onSelectScenario,
  onChangeBlueTeam,
  onChangeRedTeam,
  onSwapSides,
  onSelectGame,
  onToggleGhostMode,
  onToggleCoachedTeam,
  onTriggerGhostStep,
  onOpenAuditProPick,
  onLoadInstantDemo,
  onExportBrief,
  onOpenTransparency,
  isExportingBrief,
  isAuditing,
}) => {
  const lockedGameNumbers = new Set(previousGames.map((g) => g.game_number));

  return (
    <header className="h-14 shrink-0 bg-[#131B2E] border-b border-[#1E293B] px-3 flex items-center justify-between gap-2 whitespace-nowrap overflow-hidden">
      {/* Left: Brand + Real GRID Badge */}
      <div className="flex items-center gap-2 shrink-0">
        <div className="w-8 h-8 rounded-lg bg-[#00AEEF]/15 border border-[#00AEEF]/40 flex items-center justify-center">
          <Shield className="w-4 h-4 text-[#00AEEF]" />
        </div>
        <div className="leading-tight">
          <div className="flex items-center gap-1.5">
            <span className="font-bold tracking-tight text-white text-sm">FearlessOps</span>
            <span className="text-[9.5px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-[#00AEEF]/15 text-[#00AEEF] border border-[#00AEEF]/30">
              v2.0
            </span>
          </div>
          <p className="text-[10px] font-semibold tracking-wide text-slate-400 tabular-nums">
            REAL GRID · 728 SERIES · 1,697 GAMES
          </p>
        </div>
      </div>

      {/* Center: Scenario Picker + Blue/Red Team Selectors + G1-G5 + Ghost Sparring Controls */}
      <div className="flex items-center gap-1.5 shrink-0">
        {/* Real BO5 Scenario Switcher */}
        {scenarios.length > 0 && (
          <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2 py-1">
            <span className="text-[9.5px] font-bold uppercase text-amber-400">BO5</span>
            <select
              aria-label="Real GRID BO5 Scenario"
              value={activeScenarioId ?? ''}
              onChange={(e) => {
                if (e.target.value) onSelectScenario(e.target.value);
              }}
              className="bg-transparent text-[11px] font-semibold text-slate-200 focus:outline-none cursor-pointer max-w-[185px] truncate"
            >
              {scenarios.map((sc) => (
                <option key={sc.scenario_id} value={sc.scenario_id} className="bg-[#131B2E] text-slate-100">
                  {sc.blue_team_id} vs {sc.red_team_id} · G{sc.current_game} ({sc.fearless_locked_count}L)
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Blue vs Red 21-Team Selectors */}
        <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg px-2 py-1">
          <span className="w-2 h-2 rounded-full bg-[#3B82F6] shrink-0" />
          <select
            aria-label="Blue Side Team"
            value={blueTeamId}
            onChange={(e) => onChangeBlueTeam(e.target.value)}
            className="bg-transparent text-[11px] font-semibold text-blue-300 focus:outline-none cursor-pointer max-w-[100px]"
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
            className="p-1 rounded hover:bg-[#1B253B] text-slate-400 hover:text-white transition"
          >
            <ArrowLeftRight className="w-3 h-3" />
          </button>

          <span className="w-2 h-2 rounded-full bg-[#EF4444] shrink-0" />
          <select
            aria-label="Red Side Team"
            value={redTeamId}
            onChange={(e) => onChangeRedTeam(e.target.value)}
            className="bg-transparent text-[11px] font-semibold text-red-300 focus:outline-none cursor-pointer max-w-[100px]"
          >
            {teams.map((t) => (
              <option key={t.id} value={t.id} className="bg-[#131B2E] text-slate-100">
                {t.short_name} · {t.name}
              </option>
            ))}
          </select>
        </div>

        {/* Game 1-5 Stepper */}
        <div className="flex items-center gap-0.5 bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5">
          {[1, 2, 3, 4, 5].map((gNum) => {
            const isCurrent = gNum === currentGame;
            const isLocked = lockedGameNumbers.has(gNum) && gNum < currentGame;
            return (
              <button
                key={gNum}
                type="button"
                onClick={() => onSelectGame(gNum)}
                className={`px-1.5 py-0.5 rounded text-[10.5px] font-semibold tabular-nums transition ${
                  isCurrent
                    ? 'bg-[#00AEEF] text-[#0B0F19] font-bold'
                    : isLocked
                    ? 'bg-[#1B253B] text-emerald-300/90 hover:text-white'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
              >
                G{gNum}
                {isLocked ? '✓' : ''}
              </button>
            );
          })}
        </div>

        {/* Manual / vs. Ghost AI Toggle + Coach Side + Ghost Step */}
        <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5">
          <button
            type="button"
            onClick={onToggleGhostMode}
            title="Toggle automatic Opponent Ghost AI sparring"
            className={`flex items-center gap-1 px-2 py-0.5 rounded text-[10.5px] font-bold transition ${
              ghostMode
                ? 'bg-purple-500/25 text-purple-200 border border-purple-400/50'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Bot className="w-3 h-3" />
            <span>{ghostMode ? 'vs. Ghost AI' : 'Manual'}</span>
          </button>

          {ghostMode && (
            <button
              type="button"
              onClick={onToggleCoachedTeam}
              title="Click to switch your coached team"
              className="px-1.5 py-0.5 rounded bg-[#1B253B] text-[10px] font-bold text-[#00AEEF] hover:text-white transition"
            >
              You: {coachedTeamId}
            </button>
          )}

          <button
            type="button"
            onClick={onTriggerGhostStep}
            disabled={isGhostThinking || isDraftComplete}
            title="Execute one Opponent Ghost AI move immediately"
            className="flex items-center gap-1 px-2 py-0.5 rounded bg-purple-600/80 hover:bg-purple-500 text-white text-[10.5px] font-bold transition disabled:opacity-40"
          >
            <Play className="w-2.5 h-2.5 fill-current" />
            <span>{isGhostThinking ? 'Thinking...' : 'Ghost Step'}</span>
          </button>
        </div>
      </div>

      {/* Right: Audit Pro Pick + Instant Demo + Export Brief + Model & Data */}
      <div className="flex items-center gap-1.5 shrink-0">
        {activeScenarioId && (
          <button
            type="button"
            onClick={onOpenAuditProPick}
            disabled={isAuditing}
            className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-400/50 text-amber-300 font-bold text-[11px] transition disabled:opacity-50"
          >
            <History className="w-3.5 h-3.5 shrink-0" />
            <span>{isAuditing ? 'Auditing...' : 'Audit Pro Pick'}</span>
          </button>
        )}

        <button
          type="button"
          onClick={onLoadInstantDemo}
          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-[#0B0F19] font-bold text-[11px] transition shadow-sm shadow-[#00AEEF]/30"
        >
          <Zap className="w-3.5 h-3.5 fill-current shrink-0" />
          <span>Instant Demo</span>
        </button>

        <button
          type="button"
          onClick={onExportBrief}
          disabled={isExportingBrief}
          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#1B253B]/70 hover:bg-[#24324e] border border-[#00AEEF]/40 text-slate-100 font-semibold text-[11px] transition disabled:opacity-50"
        >
          <FileText className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
          <span>{isExportingBrief ? 'Exporting...' : 'Brief'}</span>
        </button>

        <button
          type="button"
          onClick={onOpenTransparency}
          title="Inspect Real GRID Holdout Metrics, Feature Weights & Live Import"
          className="flex items-center gap-1 px-2 py-1.5 rounded-lg bg-transparent hover:bg-[#1B253B] border border-[#1E293B] text-slate-400 hover:text-slate-100 font-medium text-[11px] transition"
        >
          <Cpu className="w-3.5 h-3.5 shrink-0" />
          <span>Model &amp; Data</span>
        </button>
      </div>
    </header>
  );
};
