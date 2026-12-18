import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { api } from './api/client';
import { BriefModal } from './components/BriefModal';
import { DraftStage } from './components/DraftStage';
import { RightIntelPanel } from './components/RightIntelPanel';
import { ScoutingPanel } from './components/ScoutingPanel';
import { ToastContainer, type ToastItem } from './components/Toast';
import { TopCommandBar } from './components/TopCommandBar';
import { TransparencyModal } from './components/TransparencyModal';
import type {
  BriefExportResponse,
  Champion,
  DraftAction,
  DraftEvaluateResponse,
  PreviousGame,
  RecommendResponse,
  ScoutingCard,
  TeamWithRoster,
  TransparencyResponse,
} from './types/api';

export const App: React.FC = () => {
  const [teams, setTeams] = useState<TeamWithRoster[]>([]);
  const [champions, setChampions] = useState<Champion[]>([]);
  const [blueTeamId, setBlueTeamId] = useState('C9');
  const [redTeamId, setRedTeamId] = useState('FLY');
  const [currentGame, setCurrentGame] = useState(3);
  const [previousGames, setPreviousGames] = useState<PreviousGame[]>([]);
  const [actions, setActions] = useState<DraftAction[]>([]);

  const [draftState, setDraftState] = useState<DraftEvaluateResponse | null>(null);
  const [recommendations, setRecommendations] = useState<RecommendResponse | null>(null);
  const [scoutingSide, setScoutingSide] = useState<'red' | 'blue'>('red');
  const [scoutingCard, setScoutingCard] = useState<ScoutingCard | null>(null);

  const [alpha, setAlpha] = useState(0.6);
  const [isRecommending, setIsRecommending] = useState(false);
  const [brief, setBrief] = useState<BriefExportResponse | null>(null);
  const [isExportingBrief, setIsExportingBrief] = useState(false);
  const [transparency, setTransparency] = useState<TransparencyResponse | null>(null);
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

  const loadInstantDemo = useCallback(
    async (notify = false) => {
      setErrorMsg(null);
      try {
        const [demo, allTeams, allChamps] = await Promise.all([
          api.getInstantDemo(),
          teams.length ? Promise.resolve(teams) : api.getTeams(),
          champions.length ? Promise.resolve(champions) : api.getChampions(),
        ]);
        setTeams(allTeams);
        setChampions(allChamps);
        setBlueTeamId(demo.blue_team.id);
        setRedTeamId(demo.red_team.id);
        setCurrentGame(demo.draft_state.current_game);
        setPreviousGames(demo.previous_games);
        setActions(demo.current_game_actions);
        setDraftState(demo.draft_state);
        setRecommendations(demo.recommendations);
        setScoutingSide('red');
        setScoutingCard(demo.red_scouting);
        setAlpha(0.6);
        if (notify) {
          pushToast('Loaded Instant Demo: Cloud9 vs. FlyQuest (BO5 Game 3)', 'info');
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Failed to load Instant Demo');
      }
    },
    [teams, champions, pushToast]
  );

  // Auto-load Instant Demo on first mount
  useEffect(() => {
    if (!initializedRef.current) {
      initializedRef.current = true;
      void loadInstantDemo(false);
    }
  }, [loadInstantDemo]);

  // Sync scouting card when team or side toggle changes
  useEffect(() => {
    const targetTeam = scoutingSide === 'red' ? redTeamId : blueTeamId;
    if (!targetTeam) return;
    let cancelled = false;
    api
      .getScouting(targetTeam)
      .then((card) => {
        if (!cancelled) setScoutingCard(card);
      })
      .catch(() => {
        // ignore transient error
      });
    return () => {
      cancelled = true;
    };
  }, [blueTeamId, redTeamId, scoutingSide]);

  // Re-evaluate draft & recommendations when state or alpha changes
  const syncDraftAndRecs = useCallback(
    async (
      bId: string,
      rId: string,
      gameNum: number,
      prevGames: PreviousGame[],
      nextActions: DraftAction[],
      nextAlpha: number
    ) => {
      setErrorMsg(null);
      setIsRecommending(true);
      try {
        const evalRes = await api.evaluateDraft({
          blue_team_id: bId,
          red_team_id: rId,
          current_game: gameNum,
          previous_games: prevGames,
          actions: nextActions,
        });
        setDraftState(evalRes);
        if (!evalRes.is_complete) {
          const recRes = await api.recommendDraft({
            blue_team_id: bId,
            red_team_id: rId,
            current_game: gameNum,
            previous_games: prevGames,
            actions: nextActions,
            alpha: nextAlpha,
            top_k: 5,
          });
          setRecommendations(recRes);
        } else {
          setRecommendations(null);
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Draft evaluation failed');
      } finally {
        setIsRecommending(false);
      }
    },
    []
  );

  // Debounced alpha recalculation
  const alphaTimerRef = useRef<number | null>(null);
  const handleAlphaChange = (val: number) => {
    setAlpha(val);
    if (alphaTimerRef.current) window.clearTimeout(alphaTimerRef.current);
    alphaTimerRef.current = window.setTimeout(() => {
      void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, actions, val);
    }, 120);
  };

  const handleSelectChampion = (championId: string) => {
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
  };

  const handleUndo = () => {
    if (actions.length === 0) return;
    const nextActions = actions.slice(0, -1);
    setActions(nextActions);
    void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, nextActions, alpha);
  };

  const handleResetGame = () => {
    setActions([]);
    void syncDraftAndRecs(blueTeamId, redTeamId, currentGame, previousGames, [], alpha);
  };

  const handleSwapSides = () => {
    const newBlue = redTeamId;
    const newRed = blueTeamId;
    setBlueTeamId(newBlue);
    setRedTeamId(newRed);
    void syncDraftAndRecs(newBlue, newRed, currentGame, previousGames, actions, alpha);
  };

  const handleChangeBlueTeam = (newBlue: string) => {
    setBlueTeamId(newBlue);
    void syncDraftAndRecs(newBlue, redTeamId, currentGame, previousGames, actions, alpha);
  };

  const handleChangeRedTeam = (newRed: string) => {
    setRedTeamId(newRed);
    void syncDraftAndRecs(blueTeamId, newRed, currentGame, previousGames, actions, alpha);
  };

  const handleSelectGame = (gameNum: number) => {
    setCurrentGame(gameNum);
    setActions([]);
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
    void syncDraftAndRecs(blueTeamId, redTeamId, nextGame, nextPrev, [], alpha);
    pushToast(`Game ${currentGame} locked (+10 champions) — Advanced to Game ${nextGame}`, 'success');
  };

  const handleExportBrief = async () => {
    setIsExportingBrief(true);
    setErrorMsg(null);
    try {
      const res = await api.exportBrief({
        blue_team_id: blueTeamId,
        red_team_id: redTeamId,
        current_game: currentGame,
        previous_games: previousGames,
        actions,
        alpha,
      });
      setBrief(res);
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
        blueTeamId={blueTeamId}
        redTeamId={redTeamId}
        currentGame={currentGame}
        previousGames={previousGames}
        onChangeBlueTeam={handleChangeBlueTeam}
        onChangeRedTeam={handleChangeRedTeam}
        onSwapSides={handleSwapSides}
        onSelectGame={handleSelectGame}
        onLoadInstantDemo={() => void loadInstantDemo(true)}
        onExportBrief={() => void handleExportBrief()}
        onOpenTransparency={() => void handleOpenTransparency()}
        isExportingBrief={isExportingBrief}
      />

      {errorMsg && (
        <div className="mx-3 mt-2 px-3 py-1.5 rounded-lg bg-red-500/15 border border-red-500/40 text-xs text-red-200 flex items-center justify-between">
          <span>{errorMsg}</span>
          <button type="button" onClick={() => setErrorMsg(null)} className="text-red-300 hover:text-white font-bold">
            Dismiss
          </button>
        </div>
      )}

      {/* 3-Column Single-Screen Tactical Command Center */}
      <div className="flex-1 min-h-0 p-3 grid grid-cols-12 gap-3">
        <div className="col-span-3 min-h-0 h-full">
          <ScoutingPanel
            blueTeamId={blueTeamId}
            redTeamId={redTeamId}
            scoutingSide={scoutingSide}
            onChangeScoutingSide={setScoutingSide}
            card={scoutingCard}
          />
        </div>

        <div className="col-span-6 min-h-0 h-full">
          <DraftStage
            champions={champions}
            championMap={championMap}
            previousGames={previousGames}
            draftState={draftState}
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
