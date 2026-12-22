"""Dual-axis BP Recommendation Engine: GRID-trained current_win_delta + fearless_tax."""

from __future__ import annotations

from app.models.win_model import WinDeltaModel
from app.schemas import (
    Champion,
    Player,
    RecommendationItem,
    RecommendRequest,
    RecommendResponse,
)
from app.services.data_store import DataStore
from app.services.draft_engine import (
    HIGH_MASTERY_THRESHOLD,
    DraftValidationError,
    evaluate_draft,
    get_shared_win_model,
)


def get_win_model() -> WinDeltaModel:
    return get_shared_win_model()


def _compute_fearless_tax(
    candidate: Champion,
    acting_players: list[Player],
    enemy_players: list[Player],
    unavailable: set[str],
    current_game: int,
    action_type: str,
) -> tuple[float, list[str]]:
    """Quantify cross-game BO5 pool pressure (0.0 .. 1.0) and strategic reasons."""
    remaining_games_factor = max(0.35, (6 - current_game) / 5.0)
    tax = 0.08
    tags: list[str] = []

    for ep in enemy_players:
        hm_entries = [e for e in ep.champion_pool if e.mastery_score >= HIGH_MASTERY_THRESHOLD]
        rem_hm = [e.champion_id for e in hm_entries if e.champion_id not in unavailable]
        if candidate.id in rem_hm:
            after_rem = len(rem_hm) - 1
            if after_rem <= 1:
                tax += 0.58 * remaining_games_factor
                tags.append(f"Critical {ep.name} ({ep.role.upper()}) squeeze: {after_rem} comfort left")
            elif after_rem == 2:
                tax += 0.42 * remaining_games_factor
                tags.append(f"Triggers {ep.name} ({ep.role.upper()}) pool alert (2 left)")
            else:
                tax += 0.24 * remaining_games_factor
                tags.append(f"Squeezes {ep.name}'s {ep.role.upper()} comfort pool")

    if action_type == "pick":
        for ap in acting_players:
            hm_entries = [e for e in ap.champion_pool if e.mastery_score >= HIGH_MASTERY_THRESHOLD]
            rem_hm = [e.champion_id for e in hm_entries if e.champion_id not in unavailable]
            if candidate.id in rem_hm:
                if len(rem_hm) <= 2:
                    tax += 0.34 * remaining_games_factor
                    tags.append(f"Secures {ap.name}'s scarce comfort ({len(rem_hm)} left)")
                else:
                    tax += 0.16 * remaining_games_factor

    if len(candidate.roles) >= 2:
        tax += 0.14 * remaining_games_factor
        tags.append(f"Flex pick ({'/'.join(r.upper() for r in candidate.roles[:2])})")

    return round(min(1.0, max(0.0, tax)), 4), tags


def _build_reason_tags(
    candidate: Champion,
    win_signals: dict[str, float],
    tax_tags: list[str],
    action_type: str,
) -> list[str]:
    reasons: list[str] = []

    for t in tax_tags:
        if t not in reasons:
            reasons.append(t)

    if win_signals["dmg_balance_gain"] >= 0.40:
        reasons.append(f"Balances {candidate.damage_type} damage profile")
    if win_signals["engage_gain"] > 0 and win_signals["frontline_gain"] > 0:
        reasons.append("Adds primary Engage + Frontline")
    elif win_signals["engage_gain"] > 0:
        reasons.append("Adds primary Engage tool")
    elif win_signals["frontline_gain"] > 0:
        reasons.append("Reinforces Frontline durability")
    elif win_signals["cc_gain"] > 0:
        reasons.append("Strengthens teamfight CC chain")

    if win_signals["mastery"] >= 0.78:
        label = "Opponent signature pick" if action_type == "ban" else "High-mastery comfort"
        reasons.append(f"{label} ({int(win_signals['mastery'] * 100)}%)")

    if len(reasons) < 2:
        reasons.append(f"Strong meta baseline ({candidate.base_win_rate * 100:.1f}% WR)")
    if len(reasons) < 2:
        reasons.append(f"Comp identity: {' / '.join(candidate.tags[:2])}")

    return reasons[:3]


def score_single_candidate(
    champion_id: str,
    req: RecommendRequest,
    store: DataStore,
) -> tuple[float, float]:
    """Return (current_win_delta, fearless_tax) for a specific candidate champion at current draft state."""
    state = evaluate_draft(req, store)
    if state.is_complete or state.next_slot is None:
        return 0.0, 0.0
    slot = state.next_slot
    acting_side = slot.side
    acting_team_id = state.blue_team_id if acting_side == "blue" else state.red_team_id
    enemy_team_id = state.red_team_id if acting_side == "blue" else state.blue_team_id

    unavailable = (
        set(state.fearless_locked)
        | set(state.blue_bans)
        | set(state.red_bans)
        | set(state.blue_picks)
        | set(state.red_picks)
    )
    ally_pick_ids = state.blue_picks if acting_side == "blue" else state.red_picks
    enemy_pick_ids = state.red_picks if acting_side == "blue" else state.blue_picks
    ally_picks = [store.champions[cid] for cid in ally_pick_ids if cid in store.champions]
    enemy_picks = [store.champions[cid] for cid in enemy_pick_ids if cid in store.champions]
    acting_players = store.players_by_team.get(acting_team_id, [])
    enemy_players = store.players_by_team.get(enemy_team_id, [])

    champ = store.champions[champion_id]
    model = get_win_model()
    win_delta, _ = model.predict_win_delta(
        candidate=champ,
        ally_picks=ally_picks,
        enemy_picks=enemy_picks,
        acting_players=acting_players,
        enemy_players=enemy_players,
        action_type=slot.action_type,
        fearless_locked=set(state.fearless_locked),
        champ_macro=store.champion_macro,
    )
    tax, _ = _compute_fearless_tax(
        candidate=champ,
        acting_players=acting_players,
        enemy_players=enemy_players,
        unavailable=unavailable,
        current_game=state.current_game,
        action_type=slot.action_type,
    )
    return win_delta, tax


def recommend_next_action(req: RecommendRequest, store: DataStore) -> RecommendResponse:
    state = evaluate_draft(req, store)
    if state.is_complete or state.next_slot is None:
        raise DraftValidationError("Draft is already complete (20/20 steps); no further actions to recommend.")

    slot = state.next_slot
    acting_side = slot.side
    acting_team_id = state.blue_team_id if acting_side == "blue" else state.red_team_id
    enemy_team_id = state.red_team_id if acting_side == "blue" else state.blue_team_id

    unavailable = (
        set(state.fearless_locked)
        | set(state.blue_bans)
        | set(state.red_bans)
        | set(state.blue_picks)
        | set(state.red_picks)
    )

    ally_pick_ids = state.blue_picks if acting_side == "blue" else state.red_picks
    enemy_pick_ids = state.red_picks if acting_side == "blue" else state.blue_picks
    ally_picks = [store.champions[cid] for cid in ally_pick_ids if cid in store.champions]
    enemy_picks = [store.champions[cid] for cid in enemy_pick_ids if cid in store.champions]

    acting_players = store.players_by_team.get(acting_team_id, [])
    enemy_players = store.players_by_team.get(enemy_team_id, [])

    filled_roles: set[str] = set()
    if slot.action_type == "pick":
        for cid in ally_pick_ids:
            champ = store.champions.get(cid)
            if champ and len(champ.roles) == 1:
                filled_roles.add(champ.roles[0])

    pro_relevant_ids: set[str] = set()
    for p in acting_players + enemy_players:
        for e in p.champion_pool:
            pro_relevant_ids.add(e.champion_id)

    model = get_win_model()
    fearless_set = set(state.fearless_locked)
    scored_rows: list[tuple[Champion, float, float, list[str]]] = []

    for cid, champ in store.champions.items():
        if cid in unavailable:
            continue
        if req.role_filter and req.role_filter not in champ.roles:
            continue
        presence = float(store.champion_macro.get(cid, {}).get("presence_rate", 0.0))
        if not req.role_filter and cid not in pro_relevant_ids and presence < 0.05 and champ.base_win_rate < 0.514:
            continue
        if (
            slot.action_type == "pick"
            and not req.role_filter
            and filled_roles
            and all(r in filled_roles for r in champ.roles)
        ):
            continue

        win_delta, win_signals = model.predict_win_delta(
            candidate=champ,
            ally_picks=ally_picks,
            enemy_picks=enemy_picks,
            acting_players=acting_players,
            enemy_players=enemy_players,
            action_type=slot.action_type,
            fearless_locked=fearless_set,
            champ_macro=store.champion_macro,
        )
        fearless_tax, tax_tags = _compute_fearless_tax(
            candidate=champ,
            acting_players=acting_players,
            enemy_players=enemy_players,
            unavailable=unavailable,
            current_game=state.current_game,
            action_type=slot.action_type,
        )
        reason_tags = _build_reason_tags(champ, win_signals, tax_tags, slot.action_type)
        scored_rows.append((champ, win_delta, fearless_tax, reason_tags))

    if not scored_rows:
        return RecommendResponse(
            acting_side=acting_side,
            acting_team_id=acting_team_id,
            action_type=slot.action_type,
            phase=slot.phase,
            alpha=req.alpha,
            recommendations=[],
        )

    win_vals = [r[1] for r in scored_rows]
    tax_vals = [r[2] for r in scored_rows]
    w_min, w_max = min(win_vals), max(win_vals)
    t_min, t_max = min(tax_vals), max(tax_vals)

    items: list[RecommendationItem] = []
    for champ, win_delta, fearless_tax, reason_tags in scored_rows:
        w_norm = (win_delta - w_min) / (w_max - w_min) if w_max > w_min else 0.5
        t_norm = (fearless_tax - t_min) / (t_max - t_min) if t_max > t_min else 0.5
        composite = round(req.alpha * w_norm + (1.0 - req.alpha) * t_norm, 4)

        items.append(
            RecommendationItem(
                champion_id=champ.id,
                champion_name=champ.name,
                icon_url=champ.icon_url,
                roles=champ.roles,
                damage_type=champ.damage_type,
                current_win_delta=win_delta,
                fearless_tax=fearless_tax,
                composite_score=composite,
                reason_tags=reason_tags,
            )
        )

    items.sort(key=lambda x: (x.composite_score, x.current_win_delta, x.fearless_tax), reverse=True)

    return RecommendResponse(
        acting_side=acting_side,
        acting_team_id=acting_team_id,
        action_type=slot.action_type,
        phase=slot.phase,
        alpha=req.alpha,
        recommendations=items[: req.top_k],
    )
