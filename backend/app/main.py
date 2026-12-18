"""FastAPI entry point for FearlessOps backend (with optional single-service SPA static hosting)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import (
    BriefExportRequest,
    BriefExportResponse,
    Champion,
    DraftAction,
    DraftEvaluateResponse,
    DraftStateRequest,
    FeatureWeight,
    GridMatchImportRequest,
    GridMatchImportResponse,
    InstantDemoResponse,
    PreviousGame,
    RecommendRequest,
    RecommendResponse,
    Role,
    ScoutingCard,
    TeamWithRoster,
    TransparencyResponse,
)
from app.services.brief import build_match_prep_brief
from app.services.data_store import get_data_store
from app.services.draft_engine import DraftValidationError, evaluate_draft
from app.services.recommender import get_win_model, recommend_next_action

app = FastAPI(
    title="FearlessOps API",
    description="LoL Macro Scouting & BO5 Fearless Draft Sandbox API (Cloud9 × JetBrains Hackathon)",
    version="0.3.0",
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
        "patch_version": store.patch_version,
        "champions_loaded": len(store.champions),
        "teams_loaded": len(store.teams),
        "players_loaded": len(store.players),
        "scouting_loaded": len(store.scouting),
    }


@app.get("/api/meta/transparency", response_model=TransparencyResponse)
def get_transparency() -> TransparencyResponse:
    store = get_data_store()
    model = get_win_model()
    weights = [FeatureWeight.model_validate(w) for w in model.get_feature_weights()]
    total_games = sum(c.sample_games for c in store.scouting.values())

    return TransparencyResponse(
        data_source=store.data_source,
        patch_version=store.patch_version,
        champions_count=len(store.champions),
        teams_count=len(store.teams),
        players_count=len(store.players),
        total_scouting_games=total_games,
        last_imported_match=store.last_imported_match,
        model_name="LogisticRegression (scikit-learn) + Fearless Tax Engine",
        model_description=(
            "Predicts per-action win probability delta from player mastery, meta baseline win rate, "
            "AP/AD damage balance, Engage/Frontline/CC coverage, and flex potential, blended with "
            "cross-game BO5 pool pressure via adjustable weight alpha."
        ),
        feature_weights=weights,
        fearless_tax_formula="Composite = alpha * norm(WinDelta) + (1 - alpha) * norm(FearlessTax)",
        fearless_tax_notes=[
            "Opponent Pool Pinch: +0.58 * game_horizon when denying/picking drops an enemy role to <= 1 high-mastery (>= 0.75) champion.",
            "Watchlist Pressure: +0.42 * game_horizon when pushing an opponent role onto Watchlist (2 high-mastery champions left).",
            "Ally Comfort Protection: +0.34 * game_horizon when securing a scarce ally comfort pick (<= 2 left) before Ban Phase 2.",
            "Multi-Role Flex Premium: +0.14 * game_horizon for 2+ role flex picks; game_horizon = max(0.35, (6 - current_game) / 5).",
        ],
    )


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
    return [store.get_team_with_roster(tid) for tid in store.teams]


@app.get("/api/scouting/{team_id}", response_model=ScoutingCard)
def get_scouting_card(team_id: str) -> ScoutingCard:
    store = get_data_store()
    key = team_id.upper()
    if key not in store.scouting:
        raise HTTPException(status_code=404, detail=f"Scouting card not found for team '{team_id}'.")
    return store.scouting[key]


@app.get("/api/demo/instant", response_model=InstantDemoResponse)
def get_instant_demo() -> InstantDemoResponse:
    store = get_data_store()
    store.reset_imports()
    demo = store.demo_series
    blue_id = demo["blue_team_id"]
    red_id = demo["red_team_id"]
    prev_games = [PreviousGame.model_validate(g) for g in demo["previous_games"]]
    actions = [DraftAction.model_validate(a) for a in demo["current_game_actions"]]

    state_req = DraftStateRequest(
        blue_team_id=blue_id,
        red_team_id=red_id,
        current_game=demo["current_game"],
        previous_games=prev_games,
        actions=actions,
    )
    draft_state = evaluate_draft(state_req, store)
    recs = recommend_next_action(
        RecommendRequest(**state_req.model_dump(), alpha=0.6, top_k=5),
        store,
    )

    return InstantDemoResponse(
        series_id=demo["series_id"],
        title=demo["title"],
        best_of=demo["best_of"],
        score=demo["score"],
        blue_team=store.get_team_with_roster(blue_id),
        red_team=store.get_team_with_roster(red_id),
        blue_scouting=store.scouting[blue_id],
        red_scouting=store.scouting[red_id],
        previous_games=prev_games,
        current_game_actions=actions,
        draft_state=draft_state,
        recommendations=recs,
    )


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
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(
            FRONTEND_DIST / "index.html",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
