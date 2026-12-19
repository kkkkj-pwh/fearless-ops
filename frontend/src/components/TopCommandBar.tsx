import React from 'react';
import {
  ArrowLeftRight,
  Bot,
  Cpu,
  FastForward,
  FileText,
  History,
  Play,
  Shield,
  Square,
  Timer,
  Zap,
} from 'lucide-react';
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
  stageClockEnabled: boolean;
  isGhostThinking: boolean;
  isAutoFinishing: boolean;
  isDraftComplete: boolean;
  onSelectScenario: (scenarioId: string) => void;
  onChangeBlueTeam: (teamId: string) => void;
  onChangeRedTeam: (teamId: string) => void;
  onSwapSides: () => void;
  onSelectGame: (gameNum: number) => void;
  onToggleGhostMode: () => void;
  onToggleCoachedTeam: () => void;
  onToggleStageClock: () => void;
  onTriggerGhostStep: () => void;
  onToggleAutoFinish: () => void;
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
  stageClockEnabled,
  isGhostThinking,
  isAutoFinishing,
  isDraftComplete,
  onSelectScenario,
  onChangeBlueTeam,
  onChangeRedTeam,
  onSwapSides,
  onSelectGame,
  onToggleGhostMode,
  onToggleCoachedTeam,
  onToggleStageClock,
  onTriggerGhostStep,
  onToggleAutoFinish,
  onOpenAuditProPick,
  onLoadInstantDemo,
  onExportBrief,
  onOpenTransparency,
  isExportingBrief,
  isAuditing,
}) => {
  const lockedGameNumbers = new Set(previousGames.map((g) => g.game_number));

  return (
    <header className="h-14 shrink-0 bg-[#131B2E] border-b border-[#1E293B] px-3 flex items-center justify-between gap-1.5 whitespace-nowrap overflow-hidden">
      {/* Left: Brand (compact on 1440px, expanded on 2xl) */}
      <div className="flex items-center gap-2 shrink-0 min-w-0">
        <div className="w-7 h-7 rounded-lg bg-[#00AEEF]/15 border border-[#00AEEF]/40 flex items-center justify-center shrink-0">
          <Shield className="w-3.5 h-3.5 text-[#00AEEF]" />
        </div>
        <div className="leading-tight">
          <div className="flex items-center gap-1">
            <span className="font-bold tracking-tight text-white text-[13px]">FearlessOps</span>
            <span className="text-[9px] font-bold uppercase px-1 py-0.5 rounded bg-[#00AEEF]/15 text-[#00AEEF] border border-[#00AEEF]/30">
              v2.5
            </span>
          </div>
          <p className="text-[9.5px] font-semibold tracking-wide text-slate-400 tabular-nums">
            <span className="hidden 2xl:inline">REAL GRID · 728 SERIES · 1,697 GAMES</span>
            <span className="2xl:hidden">GRID · 728 SERIES</span>
          </p>
        </div>
      </div>

      {/* Center: Scenario + Teams + G1-G5 + Ghost / 30s Clock / Auto-Finish */}
      <div className="flex items-center gap-1 shrink-0 min-w-0">
        {/* Scenario Picker */}
        {scenarios.length > 0 && (
          <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg px-1.5 py-1">
            <span className="text-[9px] font-bold uppercase text-amber-400">BO5</span>
            <select
              aria-label="Real GRID BO5 Scenario"
              value={activeScenarioId ?? ''}
              onChange={(e) => {
                if (e.target.value) onSelectScenario(e.target.value);
              }}
              className="bg-transparent text-[10.5px] font-semibold text-slate-200 focus:outline-none cursor-pointer max-w-[116px] 2xl:max-w-[180px] truncate"
            >
              {scenarios.map((sc) => (
                <option key={sc.scenario_id} value={sc.scenario_id} className="bg-[#131B2E] text-slate-100">
                  {sc.blue_team_id} vs {sc.red_team_id} · G{sc.current_game} ({sc.fearless_locked_count}L)
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Blue vs Red Team Selectors */}
        <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg px-1.5 py-1">
          <span className="w-1.5 h-1.5 rounded-full bg-[#3B82F6] shrink-0" />
          <select
            aria-label="Blue Side Team"
            value={blueTeamId}
            onChange={(e) => onChangeBlueTeam(e.target.value)}
            className="bg-transparent text-[10.5px] font-semibold text-blue-300 focus:outline-none cursor-pointer max-w-[54px] 2xl:max-w-[96px]"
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
            className="p-0.5 rounded hover:bg-[#1B253B] text-slate-400 hover:text-white transition"
          >
            <ArrowLeftRight className="w-3 h-3" />
          </button>

          <span className="w-1.5 h-1.5 rounded-full bg-[#EF4444] shrink-0" />
          <select
            aria-label="Red Side Team"
            value={redTeamId}
            onChange={(e) => onChangeRedTeam(e.target.value)}
            className="bg-transparent text-[10.5px] font-semibold text-red-300 focus:outline-none cursor-pointer max-w-[54px] 2xl:max-w-[96px]"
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
                className={`px-1.5 py-0.5 rounded text-[10px] font-semibold tabular-nums transition ${
                  isCurrent
                    ? 'bg-[#00AEEF] text-[#0B0F19] font-bold'
                    : isLocked
                    ? 'bg-[#1B253B] text-emerald-300/90 hover:text-white'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
              >
                G{gNum}
              </button>
            );
          })}
        </div>

        {/* Ghost AI + 30s Clock + Ghost Step + Auto-Finish */}
        <div className="flex items-center gap-1 bg-[#0B0F19] border border-[#1E293B] rounded-lg p-0.5">
          <button
            type="button"
            onClick={onToggleGhostMode}
            title="Toggle automatic Opponent Ghost AI sparring"
            className={`flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold transition ${
              ghostMode
                ? 'bg-purple-500/25 text-purple-200 border border-purple-400/50'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Bot className="w-3 h-3" />
            <span>{ghostMode ? 'vs. Ghost' : 'Manual'}</span>
          </button>

          {ghostMode && (
            <button
              type="button"
              onClick={onToggleCoachedTeam}
              title="Switch coached side"
              className="px-1.5 py-0.5 rounded bg-[#1B253B] text-[9.5px] font-bold text-[#00AEEF] hover:text-white transition"
            >
              {coachedTeamId}
            </button>
          )}

          <button
            type="button"
            onClick={onToggleStageClock}
            title="Toggle 30s Pro Stage Countdown Clock (default off)"
            className={`flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold transition ${
              stageClockEnabled
                ? 'bg-amber-500/25 text-amber-200 border border-amber-400/50'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Timer className="w-3 h-3" />
            <span className="hidden 2xl:inline">30s Clock</span>
            <span className="2xl:hidden">30s</span>
          </button>

          <button
            type="button"
            onClick={onTriggerGhostStep}
            disabled={isGhostThinking || isDraftComplete || isAutoFinishing}
            title="Execute one Opponent Ghost AI move"
            className="flex items-center gap-1 px-1.5 py-0.5 rounded bg-purple-600/80 hover:bg-purple-500 text-white text-[10px] font-bold transition disabled:opacity-40"
          >
            <Play className="w-2.5 h-2.5 fill-current" />
            <span>{isGhostThinking ? '...' : 'Ghost Step'}</span>
          </button>

          <button
            type="button"
            onClick={onToggleAutoFinish}
            disabled={isDraftComplete && !isAutoFinishing}
            title="Auto-finish remaining draft steps and show Post-Draft Verdict"
            className={`flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold transition disabled:opacity-40 ${
              isAutoFinishing
                ? 'bg-red-600 hover:bg-red-500 text-white'
                : 'bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40'
            }`}
          >
            {isAutoFinishing ? (
              <>
                <Square className="w-2.5 h-2.5 fill-current" />
                <span>Stop</span>
              </>
            ) : (
              <>
                <FastForward className="w-3 h-3" />
                <span>Auto-Finish</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Right: Audit + Demo + Brief + Model & Data */}
      <div className="flex items-center gap-1 shrink-0">
        {activeScenarioId && (
          <button
            type="button"
            onClick={onOpenAuditProPick}
            disabled={isAuditing}
            title="Audit Actual Pro Pick vs. FearlessOps Top-1"
            className="flex items-center gap-1 px-2 py-1 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-400/50 text-amber-300 font-bold text-[10.5px] transition disabled:opacity-50"
          >
            <History className="w-3 h-3 shrink-0" />
            <span className="hidden 2xl:inline">{isAuditing ? 'Auditing...' : 'Audit Pro Pick'}</span>
            <span className="2xl:hidden">Audit</span>
          </button>
        )}

        <button
          type="button"
          onClick={onLoadInstantDemo}
          title="Reset to Instant Demo (Real GRID C9 BO5 Game 5)"
          className="flex items-center gap-1 px-2 py-1 rounded-lg bg-[#00AEEF] hover:bg-[#0099d4] text-[#0B0F19] font-bold text-[10.5px] transition shadow-sm shadow-[#00AEEF]/30"
        >
          <Zap className="w-3 h-3 fill-current shrink-0" />
          <span className="hidden 2xl:inline">Instant Demo</span>
          <span className="2xl:hidden">Demo</span>
        </button>

        <button
          type="button"
          onClick={onExportBrief}
          disabled={isExportingBrief}
          title="Export Tactical Brief"
          className="flex items-center gap-1 px-2 py-1 rounded-lg bg-[#1B253B]/70 hover:bg-[#24324e] border border-[#00AEEF]/40 text-slate-100 font-semibold text-[10.5px] transition disabled:opacity-50"
        >
          <FileText className="w-3 h-3 text-[#00AEEF] shrink-0" />
          <span>Brief</span>
        </button>

        <button
          type="button"
          onClick={onOpenTransparency}
          title="Inspect 3-Tier Holdout Ablation, Feature Weights & GRID Import"
          className="flex items-center gap-1 px-2 py-1 rounded-lg bg-transparent hover:bg-[#1B253B] border border-[#1E293B] text-slate-300 hover:text-white font-medium text-[10.5px] transition"
        >
          <Cpu className="w-3 h-3 shrink-0" />
          <span className="hidden 2xl:inline">Model &amp; Data</span>
          <span className="2xl:hidden">Model</span>
        </button>
      </div>
    </header>
  );
};
