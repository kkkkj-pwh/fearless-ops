"""FastAPI entry point for FearlessOps v2.0 (Real GRID Data + SPA Single-Service Hosting)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import (
    AblationTier,
    ActualProPick,
    AuditProPickRequest,
    AuditProPickResponse,
    BriefExportRequest,
    BriefExportResponse,
    Champion,
    DraftAction,
    DraftEvaluateResponse,
    DraftStateRequest,
    DraftVerdict,
    DraftVerdictRequest,
    FeatureWeight,
    GhostMoveRequest,
    GhostMoveResponse,
    GridMatchImportRequest,
    GridMatchImportResponse,
    InstantDemoRequest,
    InstantDemoResponse,
    PreviousGame,
    RealBO5Scenario,
    RecommendRequest,
    RecommendResponse,
    Role,
    ScoutingCard,
    TeamWithRoster,
    TransparencyResponse,
)
from app.services.brief import build_match_prep_brief
from app.services.data_store import DataStore, get_data_store
from app.services.draft_engine import (
    DraftValidationError,
    compute_draft_verdict,
    evaluate_draft,
)
from app.services.ghost_sparring import compute_ghost_move
from app.services.recommender import (
    get_win_model,
    recommend_next_action,
    score_single_candidate,
)

app = FastAPI(
    title="FearlessOps API",
    description="LoL Macro Scouting & BO5 Fearless Draft Sandbox API (Cloud9 × JetBrains Hackathon v2.0)",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict:
    store = get_data_store()
    return {
        "status": "ok",
        "version": "2.0.0",
        "patch_version": store.patch_version,
        "champions_loaded": len(store.champions),
        "teams_loaded": len(store.teams),
        "players_loaded": len(store.players),
        "scouting_loaded": len(store.scouting),
        "scenarios_loaded": len(store.scenarios),
        "grid_series_parsed": store.grid_summary.get("total_series_parsed", 0),
        "grid_valid_games": store.grid_summary.get("total_valid_games", 0),
    }


def _build_transparency(store: DataStore) -> TransparencyResponse:
    model = get_win_model()
    weights = [FeatureWeight.model_validate(w) for w in model.get_feature_weights()]
    total_games = sum(c.sample_games for c in store.scouting.values())
    metrics = model.metrics or {}
    ablation = metrics.get("ablation") or {}
    holdout_metrics = ablation.get("full_model_with_mastery_comp_fearless") or {}
    ablation_tiers = [AblationTier.model_validate(t) for t in (metrics.get("ablation_tiers") or [])]

    return TransparencyResponse(
        data_source=store.data_source,
        patch_version=store.patch_version,
        champions_count=len(store.champions),
        teams_count=len(store.teams),
        players_count=len(store.players),
        total_scouting_games=total_games,
        total_grid_series=int(store.grid_summary.get("total_series_parsed", 0)),
        total_grid_games=int(store.grid_summary.get("total_valid_games", 0)),
        last_imported_match=store.last_imported_match,
        model_name=metrics.get("selected_model", "Tier 3 · Full Pro L2 LogisticRegression (B=100 Bootstrap CI)"),
        model_description=(
            "Trained chronologically on official 2025-2026 GRID LoL pro matches (80% earliest series train, "
            "20% latest series holdout; zero future leakage) with 3-tier ablation and B=100 bootstrap 95% CI."
        ),
        split_strategy=metrics.get("split_strategy", "Chronological 80/20 Series Split"),
        train_games=int(metrics.get("train_games", 0)),
        test_games=int(metrics.get("test_games", 0)),
        bootstrap_samples=int(metrics.get("bootstrap_samples", 100)),
        methodology_note=metrics.get("methodology_note", ""),
        holdout_metrics=holdout_metrics,
        ablation_tiers=ablation_tiers,
        ablation=ablation,
        model_comparison_holdout=metrics.get("model_comparison_holdout") or {},
        feature_weights=weights,
        fearless_tax_formula="Composite = alpha * norm(WinDelta) + (1 - alpha) * norm(FearlessTax)",
        fearless_tax_notes=[
            "Opponent Pool Pinch: +0.58 * game_horizon when denying/picking drops an enemy role to <= 1 high-mastery (>= 0.75) champion.",
            "Watchlist Pressure: +0.42 * game_horizon when pushing an opponent role onto Watchlist (2 high-mastery champions left).",
            "Ally Comfort Protection: +0.34 * game_horizon when securing a scarce ally comfort pick (<= 2 left) before Ban Phase 2.",
            "Multi-Role Flex Premium: +0.14 * game_horizon for 2+ role flex picks; game_horizon = max(0.35, (6 - current_game) / 5).",
        ],
    )


@app.get("/api/meta/transparency", response_model=TransparencyResponse)
def get_transparency() -> TransparencyResponse:
    return _build_transparency(get_data_store())


@app.get("/api/model/transparency", response_model=TransparencyResponse)
def get_model_transparency() -> TransparencyResponse:
    return _build_transparency(get_data_store())


@app.post("/api/data/import-match", response_model=GridMatchImportResponse)
def post_import_match(req: GridMatchImportRequest) -> GridMatchImportResponse:
    store = get_data_store()
    try:
        updated = store.import_grid_match(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return GridMatchImportResponse(
        status="imported",
        match_id=req.match_id,
        team_id=updated.team_id,
        updated_scouting=updated,
    )


@app.get("/api/champions", response_model=list[Champion])
def list_champions(
    role: Role | None = Query(default=None),
    search: str | None = Query(default=None),
) -> list[Champion]:
    store = get_data_store()
    results = list(store.champions.values())
    if role:
        results = [c for c in results if role in c.roles]
    if search:
        q = search.strip().lower()
        results = [c for c in results if q in c.name.lower() or q in c.id.lower()]
    return results


@app.get("/api/teams", response_model=list[TeamWithRoster])
def list_teams() -> list[TeamWithRoster]:
    store = get_data_store()
    teams = [store.get_team_with_roster(tid) for tid in store.teams]
    teams.sort(key=lambda t: (0 if t.id == "C9" else 1, -t.sample_games, t.name))
    return teams


@app.get("/api/scenarios", response_model=list[RealBO5Scenario])
def list_scenarios() -> list[RealBO5Scenario]:
    store = get_data_store()
    return store.scenarios


@app.get("/api/scouting/{team_id}", response_model=ScoutingCard)
def get_scouting_card(team_id: str) -> ScoutingCard:
    store = get_data_store()
    key = team_id.upper()
    if key not in store.scouting:
        raise HTTPException(status_code=404, detail=f"Scouting card not found for team '{team_id}'.")
    return store.scouting[key]


def _build_instant_demo(
    store: DataStore,
    scenario_id: str | None = None,
    team_id: str | None = None,
) -> InstantDemoResponse:
    store.reset_imports()

    scenario: RealBO5Scenario | None = None
    if scenario_id:
        scenario = store.scenarios_by_id.get(scenario_id)
        if not scenario:
            raise HTTPException(status_code=404, detail=f"Unknown scenario_id '{scenario_id}'.")
    elif team_id:
        tid = team_id.upper()
        scenario = next((s for s in store.scenarios if tid in (s.blue_team_id, s.red_team_id)), None)

    if scenario is not None:
        blue_id = scenario.blue_team_id
        red_id = scenario.red_team_id
        prev_games = scenario.previous_games
        actions = scenario.current_game_actions
        current_game = scenario.current_game
        series_id = scenario.series_id
        title = f"Instant Demo: {scenario.title}"
        score = scenario.score
        best_of = scenario.best_of
        actual_pick = scenario.actual_pro_pick
        event_name = scenario.event
        date_str = scenario.date
        chosen_scenario_id = scenario.scenario_id
    else:
        demo = store.demo_series
        blue_id = demo["blue_team_id"]
        red_id = demo["red_team_id"]
        prev_games = [PreviousGame.model_validate(g) for g in demo["previous_games"]]
        actions = [DraftAction.model_validate(a) for a in demo["current_game_actions"]]
        current_game = demo["current_game"]
        series_id = demo["series_id"]
        title = demo["title"]
        score = demo["score"]
        best_of = demo["best_of"]
        actual_pick = (
            ActualProPick.model_validate(demo["actual_pro_pick"]) if demo.get("actual_pro_pick") else None
        )
        event_name = demo.get("event")
        date_str = demo.get("date")
        chosen_scenario_id = demo.get("scenario_id")

    state_req = DraftStateRequest(
        blue_team_id=blue_id,
        red_team_id=red_id,
        current_game=current_game,
        previous_games=prev_games,
        actions=actions,
    )
    draft_state = evaluate_draft(state_req, store)
    recs = recommend_next_action(
        RecommendRequest(**state_req.model_dump(), alpha=0.6, top_k=5),
        store,
    )

    return InstantDemoResponse(
        series_id=series_id,
        scenario_id=chosen_scenario_id,
        title=title,
        event=event_name,
        date=date_str,
        best_of=best_of,
        score=score,
        blue_team=store.get_team_with_roster(blue_id),
        red_team=store.get_team_with_roster(red_id),
        blue_scouting=store.scouting[blue_id],
        red_scouting=store.scouting[red_id],
        previous_games=prev_games,
        current_game_actions=actions,
        actual_pro_pick=actual_pick,
        draft_state=draft_state,
        recommendations=recs,
    )


@app.get("/api/demo/instant", response_model=InstantDemoResponse)
def get_instant_demo(
    scenario_id: str | None = Query(default=None),
    team_id: str | None = Query(default=None),
) -> InstantDemoResponse:
    return _build_instant_demo(get_data_store(), scenario_id=scenario_id, team_id=team_id)


@app.post("/api/demo/instant", response_model=InstantDemoResponse)
def post_instant_demo(req: InstantDemoRequest | None = None) -> InstantDemoResponse:
    body = req or InstantDemoRequest()
    return _build_instant_demo(get_data_store(), scenario_id=body.scenario_id, team_id=body.team_id)


@app.post("/api/draft/audit-pro-pick", response_model=AuditProPickResponse)
def post_audit_pro_pick(req: AuditProPickRequest) -> AuditProPickResponse:
    store = get_data_store()
    if req.scenario_id:
        scenario = store.scenarios_by_id.get(req.scenario_id)
        if not scenario:
            raise HTTPException(status_code=404, detail=f"Unknown scenario_id '{req.scenario_id}'.")
    elif store.scenarios:
        scenario = store.scenarios[0]
    else:
        raise HTTPException(status_code=404, detail="No real BO5 scenarios available for audit.")

    rec_req = RecommendRequest(
        blue_team_id=scenario.blue_team_id,
        red_team_id=scenario.red_team_id,
        current_game=scenario.current_game,
        previous_games=scenario.previous_games,
        actions=scenario.current_game_actions,
        alpha=req.alpha,
        top_k=5,
    )
    recs = recommend_next_action(rec_req, store)
    if not recs.recommendations:
        raise HTTPException(status_code=400, detail="No valid recommendations available for this scenario.")

    top1 = recs.recommendations[0]
    actual = scenario.actual_pro_pick
    actual_win_delta, actual_tax = score_single_candidate(actual.champion_id, rec_req, store)

    win_prob_delta = round(top1.current_win_delta - actual_win_delta, 4)
    tax_delta = round(top1.fearless_tax - actual_tax, 4)
    matched = top1.champion_id == actual.champion_id

    if matched:
        verdict = (
            f"FearlessOps aligns with {actual.team_id}'s actual pro pick ({actual.champion_name}) "
            f"in {scenario.event} Game {scenario.current_game} (actual result: {actual.actual_outcome})."
        )
    elif actual.actual_outcome == "LOSS":
        verdict = (
            f"{actual.team_id} actually locked {actual.champion_name} and LOST Game {scenario.current_game}; "
            f"FearlessOps favored {top1.champion_name} ({win_prob_delta * 100:+.1f}% WinDelta, "
            f"{tax_delta * 100:+.0f} Fearless Tax edge) to better punish late-series pool depletion."
        )
    else:
        verdict = (
            f"{actual.team_id} won Game {scenario.current_game} with {actual.champion_name}; "
            f"FearlessOps ranked {top1.champion_name} #1 ({win_prob_delta * 100:+.1f}% WinDelta, "
            f"{tax_delta * 100:+.0f} Fearless Tax) as a higher-leverage Fearless alternative."
        )

    return AuditProPickResponse(
        scenario_id=scenario.scenario_id,
        series_id=scenario.series_id,
        event=scenario.event,
        acting_team_id=actual.team_id,
        acting_side=actual.side,
        actual_pick=actual.champion_id,
        actual_pick_name=actual.champion_name,
        actual_outcome=actual.actual_outcome,
        game_winner_team_id=actual.game_winner_team_id,
        recommended_pick=top1.champion_id,
        recommended_pick_name=top1.champion_name,
        actual_win_delta=actual_win_delta,
        recommended_win_delta=top1.current_win_delta,
        win_prob_delta=win_prob_delta,
        actual_fearless_tax=actual_tax,
        recommended_fearless_tax=top1.fearless_tax,
        fearless_tax_delta=tax_delta,
        matched_top_pick=matched,
        verdict=verdict,
    )


@app.post("/api/draft/ghost-move", response_model=GhostMoveResponse)
def post_draft_ghost_move(req: GhostMoveRequest) -> GhostMoveResponse:
    store = get_data_store()
    try:
        return compute_ghost_move(req, store)
    except DraftValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/draft/verdict", response_model=DraftVerdict)
def post_draft_verdict(req: DraftVerdictRequest) -> DraftVerdict:
    store = get_data_store()
    try:
        state = evaluate_draft(req, store)
    except DraftValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return compute_draft_verdict(state, coached_side=req.coached_side)


@app.post("/api/draft/evaluate", response_model=DraftEvaluateResponse)
def post_draft_evaluate(req: DraftStateRequest) -> DraftEvaluateResponse:
    store = get_data_store()
    try:
        return evaluate_draft(req, store)
    except DraftValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/draft/recommend", response_model=RecommendResponse)
def post_draft_recommend(req: RecommendRequest) -> RecommendResponse:
    store = get_data_store()
    try:
        return recommend_next_action(req, store)
    except DraftValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/brief/export", response_model=BriefExportResponse)
def post_brief_export(req: BriefExportRequest) -> BriefExportResponse:
    store = get_data_store()
    try:
        return build_match_prep_brief(req, store)
    except DraftValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --- Single-service production SPA hosting (auto-enabled when frontend/dist exists) ---
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if not candidate.is_relative_to(FRONTEND_DIST.resolve()):
            raise HTTPException(status_code=404, detail="Not Found")
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(
            FRONTEND_DIST / "index.html",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
