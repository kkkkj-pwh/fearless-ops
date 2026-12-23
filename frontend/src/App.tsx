import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { api } from './api/client';
import { AuditProPickModal } from './components/AuditProPickModal';
import { BriefModal } from './components/BriefModal';
import { DraftStage } from './components/DraftStage';
import { PostDraftVerdictModal } from './components/PostDraftVerdictModal';
import { RightIntelPanel } from './components/RightIntelPanel';
import { ScoutingPanel } from './components/ScoutingPanel';
import { ToastContainer, type ToastItem } from './components/Toast';
import { TopCommandBar } from './components/TopCommandBar';
import { TransparencyModal } from './components/TransparencyModal';
import type {
  AuditProPickResponse,
  BriefExportResponse,
  Champion,
  DraftAction,
  DraftEvaluateResponse,
  DraftVerdict,
  GhostMoveResponse,
  PreviousGame,
  RealBO5Scenario,
  RecommendResponse,
  ScoutingCard,
  Side,
  TeamWithRoster,
  TransparencyResponse,
} from './types/api';

export const App: React.FC = () => {
  const [teams, setTeams] = useState<TeamWithRoster[]>([]);
  const [scenarios, setScenarios] = useState<RealBO5Scenario[]>([]);
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);
  const [champions, setChampions] = useState<Champion[]>([]);
  const [blueTeamId, setBlueTeamId] = useState('FLY');
  const [redTeamId, setRedTeamId] = useState('C9');
  const [currentGame, setCurrentGame] = useState(5);
  const [previousGames, setPreviousGames] = useState<PreviousGame[]>([]);
  const [actions, setActions] = useState<DraftAction[]>([]);

  const [draftState, setDraftState] = useState<DraftEvaluateResponse | null>(null);
  const [recommendations, setRecommendations] = useState<RecommendResponse | null>(null);
  const [scoutingSide, setScoutingSide] = useState<'red' | 'blue'>('blue');
  const [scoutingCard, setScoutingCard] = useState<ScoutingCard | null>(null);

  const [alpha, setAlpha] = useState(0.6);
  const [isRecommending, setIsRecommending] = useState(false);

  // Opponent Ghost Sparring + 30s Stage Clock + Auto-Finish state
  const [ghostMode, setGhostMode] = useState(false);
  const [coachedSide, setCoachedSide] = useState<Side>('red');
  const perspectiveRef = useRef(0);
  const [isGhostThinking, setIsGhostThinking] = useState(false);
  const [lastGhostMove, setLastGhostMove] = useState<GhostMoveResponse | null>(null);
  const [stageClockEnabled, setStageClockEnabled] = useState(false);
  const [stageClockSeconds, setStageClockSeconds] = useState<number>(30);
  const [isAutoFinishing, setIsAutoFinishing] = useState(false);
  const autoFinishAbortRef = useRef(false);

  // Modals & Toasts
  const [brief, setBrief] = useState<BriefExportResponse | null>(null);
  const [isExportingBrief, setIsExportingBrief] = useState(false);
  const [transparency, setTransparency] = useState<TransparencyResponse | null>(null);
  const [auditResult, setAuditResult] = useState<AuditProPickResponse | null>(null);
  const [isAuditing, setIsAuditing] = useState(false);
  const [verdict, setVerdict] = useState<DraftVerdict | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const initializedRef = useRef(false);
  const toastIdRef = useRef(1);

  const pushToast = useCallback((message: string, tone: 'success' | 'info' = 'success') => {
    const id = toastIdRef.current++;
    setToasts((prev) => [...prev.slice(-2), { id, message, tone }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 2500);
  }, []);

  const championMap = useMemo(() => {
    const map: Record<string, Champion> = {};
    for (const c of champions) map[c.id] = c;
    return map;
  }, [champions]);

  const coachedTeamId = coachedSide === 'blue' ? blueTeamId : redTeamId;

  const openVerdictFor = useCallback(
    async (bId: string, rId: string, gameNum: number, prevGames: PreviousGame[], finalActions: DraftAction[], side = coachedSide) => {
      const perspective = perspectiveRef.current;
      try {
        const v = await api.getDraftVerdict({
          blue_team_id: bId,
          red_team_id: rId,
          current_game: gameNum,
          previous_games: prevGames,
          actions: finalActions,
          coached_side: side,
        });
        if (perspective === perspectiveRef.current) setVerdict(v);
      } catch {
        // non-blocking
      }
    },
    [coachedSide]
  );

  const loadInstantDemo = useCallback(
    async (notify = false, scenarioId?: string) => {
      autoFinishAbortRef.current = true;
      setIsAutoFinishing(false);
      setErrorMsg(null);
      setLastGhostMove(null);
      setVerdict(null);
      try {
        const [demo, allTeams, allChamps, allScenarios] = await Promise.all([
          api.getInstantDemo(scenarioId),
          teams.length ? Promise.resolve(teams) : api.getTeams(),
          champions.length ? Promise.resolve(champions) : api.getChampions(),
          scenarios.length ? Promise.resolve(scenarios) : api.getScenarios(),
        ]);
        perspectiveRef.current++;
        if (alphaTimerRef.current) window.clearTimeout(alphaTimerRef.current);
        setTeams(allTeams);
        setChampions(allChamps);
        setScenarios(allScenarios);
        setActiveScenarioId(demo.scenario_id ?? null);
        setBlueTeamId(demo.blue_team.id);
        setRedTeamId(demo.red_team.id);
        setCurrentGame(demo.draft_state.current_game);
        setPreviousGames(demo.previous_games);
        setActions(demo.current_game_actions);
        setDraftState(demo.draft_state);
        setRecommendations(demo.recommendations);

        setCoachedSide(demo.draft_state.coached_side);
        const oppSide = demo.draft_state.coached_side === 'blue' ? 'red' : 'blue';
        setScoutingSide(oppSide);
        setScoutingCard(oppSide === 'red' ? demo.red_scouting : demo.blue_scouting);
        setAlpha(0.6);

        if (notify) {
          pushToast(`Loaded ${demo.title}`, 'info');
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Failed to load Instant Demo');
      }
    },
    [teams, champions, scenarios, pushToast]
  );

  useEffect(() => {
    if (!initializedRef.current) {
      initializedRef.current = true;
      void loadInstantDemo(false);
    }
  }, [loadInstantDemo]);

  useEffect(() => {
    const targetTeam = scoutingSide === 'red' ? redTeamId : blueTeamId;
    if (!targetTeam) return;
    let cancelled = false;
    api
      .getScouting(targetTeam)
      .then((card) => {
        if (!cancelled) setScoutingCard(card);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [blueTeamId, redTeamId, scoutingSide]);

  const syncDraftAndRecs = useCallback(
    async (
      bId: string,
      rId: string,
      gameNum: number,
      prevGames: PreviousGame[],
      nextActions: DraftAction[],
      nextAlpha: number,
      side = coachedSide
    ) => {
      const perspective = perspectiveRef.current;
      setErrorMsg(null);
      setIsRecommending(true);
      try {
        const evalRes = await api.evaluateDraft({
          blue_team_id: bId,
          red_team_id: rId,
          coached_side: side,
          current_game: gameNum,
          previous_games: prevGames,
          actions: nextActions,
        });
        if (perspective !== perspectiveRef.current) return;
        setDraftState(evalRes);
        if (!evalRes.is_complete) {
          const recRes = await api.recommendDraft({
            blue_team_id: bId,
            red_team_id: rId,
            coached_side: side,
            current_game: gameNum,
            previous_games: prevGames,
            actions: nextActions,
            alpha: nextAlpha,
            top_k: 5,
          });
          if (perspective === perspectiveRef.current) setRecommendations(recRes);
        } else {
          setRecommendations(null);
          void openVerdictFor(bId, rId, gameNum, prevGames, nextActions, side);
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Draft evaluation failed');
      } finally {
        setIsRecommending(false);
      }
    },
    [coachedSide, openVerdictFor]
  );

  const executeGhostStep = useCallback(async () => {
    if (!draftState || draftState.is_complete || isGhostThinking) return;
    const perspective = perspectiveRef.current;
    setIsGhostThinking(true);
    setErrorMsg(null);
    try {
      const res = await api.ghostMove({
        blue_team_id: blueTeamId,
        red_team_id: redTeamId,
        coached_side: coachedSide,
        current_game: currentGame,
        previous_games: previousGames,
        actions,
        apply: true,
        alpha,
      });
      if (perspective !== perspectiveRef.current) return;
      setActions(res.updated_actions);
      setDraftState(res.draft_state);
      setRecommendations(res.recommendations);
      setLastGhostMove(res);
      if (res.draft_state.is_complete) {
        void openVerdictFor(blueTeamId, redTeamId, currentGame, previousGames, res.updated_actions);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Ghost AI move failed');
    } finally {
      setIsGhostThinking(false);
    }
  }, [draftState, isGhostThinking, blueTeamId, redTeamId, coachedSide, currentGame, previousGames, actions, alpha, openVerdictFor]);

  // Auto-trigger Opponent Ghost AI (~600ms delay) when ghostMode is ON and it is the opponent's turn
  useEffect(() => {
    if (
      !ghostMode ||
      isAutoFinishing ||
      !draftState ||
      draftState.is_complete ||
      !draftState.next_slot ||
      isGhostThinking
    ) {
      return;
    }
    const actingTeam = draftState.next_slot.side === 'blue' ? blueTeamId : redTeamId;
    if (actingTeam === coachedTeamId) return;

    const timer = window.setTimeout(() => {
      void executeGhostStep();
    }, 600);
    return () => window.clearTimeout(timer);
  }, [ghostMode, isAutoFinishing, draftState, blueTeamId, redTeamId, coachedTeamId, isGhostThinking, executeGhostStep]);

  const handleSelectChampion = useCallback(
    (championId: string) => {
      if (!draftState?.next_slot) return;
      const slot = draftState.next_slot;
      const nextActions: DraftAction[] = [
        ...actions,
        {
          phase: slot.phase,
          side: slot.side,
          action_type: slot.action_type,
          champion_id: championId,
        },
      ];
      setActions(nextActions);
      void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, nextActions, alpha);
    },
    [draftState, actions, blueTeamId, redTeamId, currentGame, previousGames, alpha, syncDraftAndRecs]
  );

  // 30s Stage Countdown Clock (active only when toggled ON and it is coached team's turn or manual mode)
  const isClockActive =
    stageClockEnabled &&
    !isAutoFinishing &&
    Boolean(draftState && !draftState.is_complete && draftState.next_slot) &&
    (!ghostMode ||
      (draftState?.next_slot?.side === 'blue' ? blueTeamId : redTeamId) === coachedTeamId);

  useEffect(() => {
    if (!isClockActive) {
      setStageClockSeconds(30);
      return;
    }
    setStageClockSeconds(30);
    const interval = window.setInterval(() => {
      setStageClockSeconds((prev) => {
        if (prev <= 1) {
          window.clearInterval(interval);
          const topRec = recommendations?.recommendations?.[0];
          if (topRec) {
            pushToast(`Clock Expired · Auto-Locked Top Rec (${topRec.champion_name})`, 'info');
            handleSelectChampion(topRec.champion_id);
          }
          return 30;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(interval);
  }, [isClockActive, actions.length, recommendations, handleSelectChampion, pushToast]);

  // Auto-Finish remaining steps at ~200ms cadence -> triggers Post-Draft Verdict modal at 20/20
  const handleToggleAutoFinish = async () => {
    if (isAutoFinishing) {
      autoFinishAbortRef.current = true;
      setIsAutoFinishing(false);
      return;
    }
    if (!draftState || draftState.is_complete) return;

    autoFinishAbortRef.current = false;
    setIsAutoFinishing(true);
    setErrorMsg(null);

    let currActions = [...actions];
    let currState = draftState;
    try {
      while (!currState.is_complete && !autoFinishAbortRef.current) {
        const res = await api.ghostMove({
          blue_team_id: blueTeamId,
          red_team_id: redTeamId,
          coached_side: coachedSide,
          current_game: currentGame,
          previous_games: previousGames,
          actions: currActions,
          apply: true,
          alpha,
        });
        if (autoFinishAbortRef.current) return;
        currActions = res.updated_actions;
        currState = res.draft_state;
        setActions(currActions);
        setDraftState(currState);
        setRecommendations(res.recommendations);
        setLastGhostMove(res);
        if (!currState.is_complete && !autoFinishAbortRef.current) {
          await new Promise((resolve) => window.setTimeout(resolve, 200));
        }
      }
      if (currState.is_complete && !autoFinishAbortRef.current) {
        await openVerdictFor(blueTeamId, redTeamId, currentGame, previousGames, currActions);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Auto-Finish failed');
    } finally {
      setIsAutoFinishing(false);
    }
  };

  // Debounced alpha recalculation
  const alphaTimerRef = useRef<number | null>(null);
  const handleAlphaChange = (val: number) => {
    setAlpha(val);
    if (alphaTimerRef.current) window.clearTimeout(alphaTimerRef.current);
    alphaTimerRef.current = window.setTimeout(() => {
      void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, actions, val);
    }, 120);
  };

  const handleUndo = () => {
    if (actions.length === 0) return;
    autoFinishAbortRef.current = true;
    setIsAutoFinishing(false);
    const nextActions = actions.slice(0, -1);
    setActions(nextActions);
    setLastGhostMove(null);
    setVerdict(null);
    void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, nextActions, alpha);
  };

  const handleResetGame = () => {
    autoFinishAbortRef.current = true;
    setIsAutoFinishing(false);
    setActions([]);
    setLastGhostMove(null);
    setVerdict(null);
    void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, [], alpha);
  };

  const switchCoachedSide = (newBlue: string, newRed: string) => {
    const nextSide = coachedSide === 'blue' ? 'red' : 'blue';
    perspectiveRef.current++;
    autoFinishAbortRef.current = true;
    if (alphaTimerRef.current) window.clearTimeout(alphaTimerRef.current);
    setCoachedSide(nextSide);
    setScoutingSide(coachedSide);
    setLastGhostMove(null);
    void syncDraftAndRecs(newBlue, newRed, currentGame, previousGames, actions, alpha, nextSide);
  };

  const handleSwapSides = () => {
    const newBlue = redTeamId;
    const newRed = blueTeamId;
    setBlueTeamId(newBlue);
    setRedTeamId(newRed);
    switchCoachedSide(newBlue, newRed);
  };

  const handleChangeBlueTeam = (newBlue: string) => {
    setBlueTeamId(newBlue);
    setActiveScenarioId(null);
    setLastGhostMove(null);
    void syncDraftAndRecs(newBlue, redTeamId, currentGame, previousGames, actions, alpha);
  };

  const handleChangeRedTeam = (newRed: string) => {
    setRedTeamId(newRed);
    setActiveScenarioId(null);
    setLastGhostMove(null);
    void syncDraftAndRecs(blueTeamId, newRed, currentGame, previousGames, actions, alpha);
  };

  const handleSelectGame = (gameNum: number) => {
    autoFinishAbortRef.current = true;
    setIsAutoFinishing(false);
    setCurrentGame(gameNum);
    setActions([]);
    setLastGhostMove(null);
    setVerdict(null);
    void syncDraftAndRecs(blueTeamId, redTeamId, gameNum, previousGames, [], alpha);
  };

  const handleCompleteAndAdvance = () => {
    if (!draftState || !draftState.is_complete || currentGame >= 5) return;
    const completedGame: PreviousGame = {
      game_number: currentGame,
      blue_team_id: blueTeamId,
      red_team_id: redTeamId,
      winner_team_id: draftState.blue_win_prob >= 0.5 ? blueTeamId : redTeamId,
      blue_picks: draftState.blue_picks,
      red_picks: draftState.red_picks,
    };
    const nextPrev = [
      ...previousGames.filter((g) => g.game_number !== currentGame),
      completedGame,
    ];
    const nextGame = currentGame + 1;
    setPreviousGames(nextPrev);
    setCurrentGame(nextGame);
    setActions([]);
    setLastGhostMove(null);
    setVerdict(null);
    void syncDraftAndRecs(blueTeamId, redTeamId, nextGame, nextPrev, [], alpha);
    pushToast(`Game ${currentGame} locked (+10 champions) — Advanced to Game ${nextGame}`, 'success');
  };

  const handleOpenAuditProPick = async () => {
    setIsAuditing(true);
    setErrorMsg(null);
    try {
      const res = await api.auditProPick(activeScenarioId, alpha);
      setAuditResult(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to audit actual pro pick');
    } finally {
      setIsAuditing(false);
    }
  };

  const handleExportBrief = async () => {
    const perspective = perspectiveRef.current;
    setIsExportingBrief(true);
    setErrorMsg(null);
    try {
      const res = await api.exportBrief({
        blue_team_id: blueTeamId,
        red_team_id: redTeamId,
        coached_side: coachedSide,
        current_game: currentGame,
        previous_games: previousGames,
        actions,
        alpha,
      });
      if (perspective === perspectiveRef.current) setBrief(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to export Tactical Brief');
    } finally {
      setIsExportingBrief(false);
    }
  };

  const handleOpenTransparency = async () => {
    setErrorMsg(null);
    try {
      const meta = await api.getTransparency();
      setTransparency(meta);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load Model & Data metadata');
    }
  };

  return (
    <div className="h-screen w-screen overflow-hidden bg-[#0B0F19] text-slate-100 flex flex-col">
      <TopCommandBar
        teams={teams}
        scenarios={scenarios}
        activeScenarioId={activeScenarioId}
        blueTeamId={blueTeamId}
        redTeamId={redTeamId}
        currentGame={currentGame}
        previousGames={previousGames}
        ghostMode={ghostMode}
        coachedTeamId={coachedTeamId}
        stageClockEnabled={stageClockEnabled}
        isGhostThinking={isGhostThinking}
        isAutoFinishing={isAutoFinishing}
        isDraftComplete={Boolean(draftState?.is_complete)}
        onSelectScenario={(sid) => void loadInstantDemo(true, sid)}
        onChangeBlueTeam={handleChangeBlueTeam}
        onChangeRedTeam={handleChangeRedTeam}
        onSwapSides={handleSwapSides}
        onSelectGame={handleSelectGame}
        onToggleGhostMode={() => {
          setGhostMode((prev) => {
            const next = !prev;
            pushToast(
              next ? `vs. Ghost AI enabled (Coaching ${coachedTeamId})` : 'Switched to Manual Sandbox mode',
              'info'
            );
            return next;
          });
        }}
        onToggleCoachedTeam={() => {
          const nextCoach = coachedTeamId === blueTeamId ? redTeamId : blueTeamId;
          switchCoachedSide(blueTeamId, redTeamId);
          pushToast(`Now coaching ${nextCoach} (${coachedSide === 'blue' ? 'RED' : 'BLUE'})`, 'info');
        }}
        onToggleStageClock={() => {
          setStageClockEnabled((prev) => {
            const next = !prev;
            pushToast(next ? '30s Pro Stage Clock enabled' : '30s Stage Clock turned off', 'info');
            return next;
          });
        }}
        onTriggerGhostStep={() => void executeGhostStep()}
        onToggleAutoFinish={() => void handleToggleAutoFinish()}
        onOpenAuditProPick={() => void handleOpenAuditProPick()}
        onLoadInstantDemo={() => void loadInstantDemo(true)}
        onExportBrief={() => void handleExportBrief()}
        onOpenTransparency={() => void handleOpenTransparency()}
        isExportingBrief={isExportingBrief}
        isAuditing={isAuditing}
      />

      {errorMsg && (
        <div className="mx-3 mt-1.5 px-3 py-1 rounded-lg bg-red-500/15 border border-red-500/40 text-xs text-red-200 flex items-center justify-between shrink-0">
          <span>{errorMsg}</span>
          <button type="button" onClick={() => setErrorMsg(null)} className="text-red-300 hover:text-white font-bold">
            Dismiss
          </button>
        </div>
      )}

      {/* 3-Column Zero-Scroll Single-Screen Tactical Command Center */}
      <div className="flex-1 min-h-0 p-2.5 grid grid-cols-12 gap-2.5">
        <div className="col-span-3 min-h-0 h-full">
          <ScoutingPanel
            blueTeamId={blueTeamId}
            redTeamId={redTeamId}
            scoutingSide={scoutingSide}
            onChangeScoutingSide={setScoutingSide}
            card={scoutingCard}
            championMap={championMap}
          />
        </div>

        <div className="col-span-6 min-h-0 h-full">
          <DraftStage
            champions={champions}
            championMap={championMap}
            previousGames={previousGames}
            draftState={draftState}
            lastGhostMove={lastGhostMove}
            stageClockSeconds={isClockActive ? stageClockSeconds : null}
            onDismissGhostMove={() => setLastGhostMove(null)}
            onSelectChampion={handleSelectChampion}
            onUndo={handleUndo}
            onResetGame={handleResetGame}
            onCompleteAndAdvance={handleCompleteAndAdvance}
          />
        </div>

        <div className="col-span-3 min-h-0 h-full">
          <RightIntelPanel
            championMap={championMap}
            draftState={draftState}
            recommendations={recommendations}
            alpha={alpha}
            onChangeAlpha={handleAlphaChange}
            onExecuteRecommendation={handleSelectChampion}
            isRecommending={isRecommending}
          />
        </div>
      </div>

      <PostDraftVerdictModal
        verdict={verdict}
        onClose={() => setVerdict(null)}
        onExportBrief={() => void handleExportBrief()}
      />
      <AuditProPickModal
        audit={auditResult}
        championMap={championMap}
        onClose={() => setAuditResult(null)}
      />
      <BriefModal
        brief={brief}
        onClose={() => setBrief(null)}
        onCopied={() => pushToast('Tactical Brief Markdown copied to clipboard', 'success')}
      />
      <TransparencyModal
        data={transparency}
        targetTeamId={scoutingSide === 'red' ? redTeamId : blueTeamId}
        onClose={() => setTransparency(null)}
        onImported={(updated, refreshedMeta, matchId) => {
          setScoutingCard(updated);
          setTransparency(refreshedMeta);
          pushToast(`GRID Match ${matchId} imported — ${updated.team_id} scouting updated`, 'success');
        }}
      />
      <ToastContainer toasts={toasts} />
    </div>
  );
};

export default App;
