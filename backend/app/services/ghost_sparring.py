"""Opponent Ghost Sparring Engine grounded in real GRID pro scouting data.

Selects an in-character BAN or PICK for the active team while strictly enforcing
BO5 Fearless Draft invariants (zero globally locked or duplicate selections, safe
under Game 5 40+ locked champions).
"""

from __future__ import annotations

from app.schemas import (
    Champion,
    DraftAction,
    GhostAlternative,
    GhostMoveRequest,
    GhostMoveResponse,
    RecommendRequest,
)
from app.services.data_store import DataStore
from app.services.draft_engine import (
    HIGH_MASTERY_THRESHOLD,
    DraftValidationError,
    evaluate_draft,
    get_shared_win_model,
)
from app.services.recommender import recommend_next_action


def compute_ghost_move(req: GhostMoveRequest, store: DataStore) -> GhostMoveResponse:
    state = evaluate_draft(req, store)
    if state.is_complete or state.next_slot is None:
        raise DraftValidationError("Draft is already complete (20/20 steps); Ghost AI has no remaining move.")

    slot = state.next_slot
    acting_side = slot.side
    acting_team_id = state.blue_team_id if acting_side == "blue" else state.red_team_id
    enemy_team_id = state.red_team_id if acting_side == "blue" else state.blue_team_id

    acting_team = store.teams[acting_team_id]
    acting_scout = store.scouting.get(acting_team_id)
    acting_players = store.players_by_team.get(acting_team_id, [])
    enemy_players = store.players_by_team.get(enemy_team_id, [])

    unavailable = (
        set(state.fearless_locked)
        | set(state.blue_bans)
        | set(state.red_bans)
        | set(state.blue_picks)
        | set(state.red_picks)
    )
    fearless_set = set(state.fearless_locked)

    ally_pick_ids = state.blue_picks if acting_side == "blue" else state.red_picks
    enemy_pick_ids = state.red_picks if acting_side == "blue" else state.blue_picks
    ally_champs = [store.champions[cid] for cid in ally_pick_ids if cid in store.champions]
    enemy_champs = [store.champions[cid] for cid in enemy_pick_ids if cid in store.champions]

    # Identify already-filled single-role slots for acting team on PICK turns
    filled_roles: set[str] = set()
    if slot.action_type == "pick":
        for cid in ally_pick_ids:
            ch = store.champions.get(cid)
            if ch and len(ch.roles) == 1:
                filled_roles.add(ch.roles[0])

    # Extract real GRID side tendencies for the acting team
    blue_fp_rates: dict[str, tuple[float, int]] = {}
    red_ban_rates: dict[str, tuple[float, int]] = {}
    if acting_scout and acting_scout.side_tendencies:
        for item in acting_scout.side_tendencies.blue_first_picks:
            blue_fp_rates[item.champion_id] = (item.rate, item.count)
        for item in acting_scout.side_tendencies.red_first_bans:
            red_ban_rates[item.champion_id] = (item.rate, item.count)

    # Precompute enemy pool pressure status for BAN targeting
    enemy_remaining_hm: dict[str, list[tuple[str, str, int, float]]] = {}
    for ep in enemy_players:
        hm_list = [e for e in ep.champion_pool if e.mastery_score >= HIGH_MASTERY_THRESHOLD]
        rem_hm = [e for e in hm_list if e.champion_id not in unavailable]
        for e in rem_hm:
            enemy_remaining_hm.setdefault(e.champion_id, []).append(
                (ep.name, ep.role.upper(), len(rem_hm), e.mastery_score)
            )

    # Precompute acting team player comfort pools for PICK selection
    ally_comfort: dict[str, tuple[str, str, float, int]] = {}
    for ap in acting_players:
        if ap.role in filled_roles:
            continue
        for e in ap.champion_pool:
            if e.champion_id in unavailable:
                continue
            prev = ally_comfort.get(e.champion_id)
            if prev is None or e.mastery_score > prev[2]:
                ally_comfort[e.champion_id] = (ap.name, ap.role.upper(), e.mastery_score, e.games)

    win_model = get_shared_win_model()
    scored: list[tuple[float, Champion, str, str]] = []

    for cid, champ in store.champions.items():
        if cid in unavailable:
            continue
        macro = store.champion_macro.get(cid, {})
        presence = float(macro.get("presence_rate", 0.0))
        avg_gd15 = int(macro.get("avg_gd15", 0))

        # Keep candidate set competitive & fast while guaranteeing fallback even in extreme Game 5 states
        if slot.action_type == "ban":
            in_tendency = cid in red_ban_rates
            in_enemy_pool = cid in enemy_remaining_hm
            if not in_tendency and not in_enemy_pool and presence < 0.06:
                continue

            score = presence * 38.0
            reason_parts: list[str] = []
            short_note = f"{presence * 100:.0f}% pro presence"

            if in_enemy_pool:
                # Pick highest-pressure opponent player for this champion
                target_p = min(enemy_remaining_hm[cid], key=lambda x: (x[2], -x[3]))
                pname, prole, rem_cnt, mastery = target_p
                if rem_cnt <= 1:
                    score += 46.0 + mastery * 12.0
                    reason_parts.append(
                        f"targets {pname}'s ({prole}) last remaining high-mastery pick ({int(mastery * 100)}% mastery)"
                    )
                    short_note = f"Pinches {pname}'s last {prole} comfort"
                elif rem_cnt == 2:
                    score += 36.0 + mastery * 10.0
                    reason_parts.append(
                        f"squeezes {pname} ({prole}, Watchlist: 2 comfort picks left)"
                    )
                    short_note = f"Drops {pname} ({prole}) to CRITICAL"
                else:
                    score += 22.0 + mastery * 8.0
                    reason_parts.append(f"denies {pname}'s signature {prole} pick ({int(mastery * 100)}% mastery)")
                    short_note = f"Denies {pname} {prole} comfort"

            if acting_side == "red" and in_tendency:
                rate, cnt = red_ban_rates[cid]
                score += 24.0 + rate * 25.0
                reason_parts.append(f"matches {acting_team.id}'s real GRID Red-side Ban1 tendency ({cnt}x)")
                if not in_enemy_pool:
                    short_note = f"GRID Red Ban1 priority ({cnt}x)"

            if not reason_parts:
                reason_parts.append(f"removes a high-priority meta threat ({presence * 100:.1f}% GRID presence)")

            rationale = (
                f"{acting_team.name} Ghost bans {champ.name} ({acting_side.upper()} {slot.phase}): "
                + "; ".join(reason_parts[:2])
                + "."
            )
            scored.append((score, champ, rationale, short_note))
        else:
            # PICK turn
            if filled_roles and all(r in filled_roles for r in champ.roles):
                continue
            in_fp = cid in blue_fp_rates
            in_ally = cid in ally_comfort
            if not in_fp and not in_ally and presence < 0.06:
                continue

            win_delta, _ = win_model.predict_win_delta(
                candidate=champ,
                ally_picks=ally_champs,
                enemy_picks=enemy_champs,
                acting_players=acting_players,
                enemy_players=enemy_players,
                action_type="pick",
                fearless_locked=fearless_set,
                champ_macro=store.champion_macro,
            )

            score = 26.0 + presence * 24.0 + max(-0.08, min(0.10, win_delta)) * 220.0
            reason_parts = []
            short_note = f"{win_delta * 100:+.1f}% WinDelta"

            if acting_side == "blue" and len(ally_pick_ids) == 0 and in_fp:
                rate, cnt = blue_fp_rates[cid]
                score += 26.0 + rate * 28.0
                reason_parts.append(f"matches {acting_team.id}'s real GRID Blue B1 priority ({cnt}x)")
                short_note = f"GRID Blue B1 priority ({cnt}x)"

            if in_ally:
                pname, prole, mastery, games = ally_comfort[cid]
                score += 28.0 * mastery + min(8.0, games * 0.8)
                reason_parts.append(
                    f"secures {pname}'s proven {prole} comfort ({int(mastery * 100)}% mastery across {games} GRID games)"
                )
                if short_note.startswith(("+", "-")):
                    short_note = f"{pname} {prole} comfort ({int(mastery * 100)}%)"

            if avg_gd15 >= 350:
                score += 6.0
                reason_parts.append(f"adds early lane tempo (+{avg_gd15} avg GD@15)")

            if not reason_parts:
                reason_parts.append(
                    f"fits unfilled roster role with {win_delta * 100:+.1f}% model WinDelta and {presence * 100:.1f}% GRID presence"
                )

            rationale = (
                f"{acting_team.name} Ghost locks {champ.name} ({acting_side.upper()} {slot.phase}): "
                + "; ".join(reason_parts[:2])
                + "."
            )
            scored.append((score, champ, rationale, short_note))

    # Ultimate safety fallback (even if all comfort/high-presence pools were somehow exhausted)
    if not scored:
        for cid, champ in store.champions.items():
            if cid in unavailable:
                continue
            scored.append(
                (
                    50.0 + champ.base_win_rate * 20.0,
                    champ,
                    f"{acting_team.name} Ghost selects {champ.name} as best available fallback in deep Fearless pool.",
                    "Deep Fearless fallback",
                )
            )
            if len(scored) >= 3:
                break

    scored.sort(key=lambda x: (x[0], x[1].base_win_rate), reverse=True)
    max_raw = scored[0][0] if scored else 1.0

    def _to_style_score(raw: float) -> int:
        if max_raw <= 0:
            return 70
        norm = raw / max_raw
        return max(40, min(99, round(58 + norm * 38)))

    best_raw, best_champ, best_rationale, _ = scored[0]
    alternatives = [
        GhostAlternative(
            champion_id=c.id,
            champion_name=c.name,
            style_score=_to_style_score(r),
            note=note,
        )
        for r, c, _, note in scored[1:3]
    ]

    next_actions = list(req.actions)
    if req.apply:
        next_actions.append(
            DraftAction(
                phase=slot.phase,
                side=slot.side,
                action_type=slot.action_type,
                champion_id=best_champ.id,
            )
        )
        updated_state = evaluate_draft(
            req.model_copy(update={"actions": next_actions}),
            store,
        )
    else:
        updated_state = state

    updated_recs = None
    if not updated_state.is_complete:
        updated_recs = recommend_next_action(
            RecommendRequest(
                blue_team_id=req.blue_team_id,
                red_team_id=req.red_team_id,
                coached_side=updated_state.coached_side,
                current_game=req.current_game,
                previous_games=req.previous_games,
                actions=next_actions,
                alpha=req.alpha,
                top_k=5,
            ),
            store,
        )

    return GhostMoveResponse(
        champion_id=best_champ.id,
        champion_name=best_champ.name,
        action_type="BAN" if slot.action_type == "ban" else "PICK",
        side="BLUE" if acting_side == "blue" else "RED",
        acting_team=acting_team.name,
        style_score=_to_style_score(best_raw),
        tactical_rationale=best_rationale,
        alternatives=alternatives,
        applied=req.apply,
        updated_actions=next_actions,
        draft_state=updated_state,
        recommendations=updated_recs,
    )
