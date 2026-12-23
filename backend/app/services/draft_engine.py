"""BO5 Fearless Draft state machine, Pool Depletion Radar, and Live 0-15m Map Script."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from app.models.win_model import WinDeltaModel
from app.schemas import (
    Champion,
    CompSummary,
    DraftEvaluateResponse,
    DraftSlot,
    DraftStateRequest,
    DraftVerdict,
    LanePrioItem,
    LiveMapScript,
    ObjectiveEdge,
    Player,
    PlayerPoolStatus,
    PoolDepletionAlert,
    PreviousGame,
    Side,
)
from app.services.checkmate_pinch import HIGH_MASTERY_THRESHOLD, analyze_checkmate_pinch
from app.services.data_store import DataStore

POOL_DEPLETION_LIMIT = 2


@lru_cache(maxsize=1)
def get_shared_win_model() -> WinDeltaModel:
    return WinDeltaModel()


# Standard pro LoL 20-step BP sequence:
# Ban1[6] -> Pick1[6] -> Ban2[4] -> Pick2[4]
PRO_DRAFT_SEQUENCE: list[DraftSlot] = [
    DraftSlot(step_index=0, phase="Ban1", side="blue", action_type="ban"),
    DraftSlot(step_index=1, phase="Ban1", side="red", action_type="ban"),
    DraftSlot(step_index=2, phase="Ban1", side="blue", action_type="ban"),
    DraftSlot(step_index=3, phase="Ban1", side="red", action_type="ban"),
    DraftSlot(step_index=4, phase="Ban1", side="blue", action_type="ban"),
    DraftSlot(step_index=5, phase="Ban1", side="red", action_type="ban"),
    DraftSlot(step_index=6, phase="Pick1", side="blue", action_type="pick"),
    DraftSlot(step_index=7, phase="Pick1", side="red", action_type="pick"),
    DraftSlot(step_index=8, phase="Pick1", side="red", action_type="pick"),
    DraftSlot(step_index=9, phase="Pick1", side="blue", action_type="pick"),
    DraftSlot(step_index=10, phase="Pick1", side="blue", action_type="pick"),
    DraftSlot(step_index=11, phase="Pick1", side="red", action_type="pick"),
    DraftSlot(step_index=12, phase="Ban2", side="red", action_type="ban"),
    DraftSlot(step_index=13, phase="Ban2", side="blue", action_type="ban"),
    DraftSlot(step_index=14, phase="Ban2", side="red", action_type="ban"),
    DraftSlot(step_index=15, phase="Ban2", side="blue", action_type="ban"),
    DraftSlot(step_index=16, phase="Pick2", side="red", action_type="pick"),
    DraftSlot(step_index=17, phase="Pick2", side="blue", action_type="pick"),
    DraftSlot(step_index=18, phase="Pick2", side="blue", action_type="pick"),
    DraftSlot(step_index=19, phase="Pick2", side="red", action_type="pick"),
]


class DraftValidationError(ValueError):
    """Raised when a draft action violates BO5 Fearless Draft rules."""


def compute_fearless_locked(previous_games: list[PreviousGame], current_game: int) -> list[str]:
    """Collect all champions picked in games 1..(current_game - 1)."""
    locked: list[str] = []
    seen: set[str] = set()
    for g in sorted(previous_games, key=lambda x: x.game_number):
        if g.game_number >= current_game:
            continue
        for cid in g.blue_picks + g.red_picks:
            if cid not in seen:
                seen.add(cid)
                locked.append(cid)
    return locked


def _evaluate_player_pools(
    players: list[Player],
    side: Side,
    unavailable: set[str],
) -> tuple[list[PlayerPoolStatus], list[PoolDepletionAlert]]:
    radar: list[PlayerPoolStatus] = []
    alerts: list[PoolDepletionAlert] = []

    for player in players:
        high_mastery = [
            e.champion_id for e in player.champion_pool if e.mastery_score >= HIGH_MASTERY_THRESHOLD
        ]
        remaining = [cid for cid in high_mastery if cid not in unavailable]
        used_or_banned = [cid for cid in high_mastery if cid in unavailable]

        rem_count = len(remaining)
        alert_level: Literal["healthy", "watchlist", "critical"]
        if rem_count <= 1:
            alert_level = "critical"
        elif rem_count == POOL_DEPLETION_LIMIT:
            alert_level = "watchlist"
        else:
            alert_level = "healthy"

        radar.append(
            PlayerPoolStatus(
                team_id=player.team_id,
                side=side,
                player_id=player.player_id,
                player_name=player.name,
                role=player.role,
                total_high_mastery=len(high_mastery),
                remaining_high_mastery=rem_count,
                remaining_champions=remaining,
                unavailable_champions=used_or_banned,
                alert_level=alert_level,
            )
        )

        if rem_count <= POOL_DEPLETION_LIMIT:
            severity: Literal["watchlist", "critical"] = "critical" if rem_count <= 1 else "watchlist"
            rem_text = ", ".join(remaining) if remaining else "None"
            tier_label = "CRITICAL" if severity == "critical" else "WATCHLIST"
            alerts.append(
                PoolDepletionAlert(
                    team_id=player.team_id,
                    side=side,
                    player_id=player.player_id,
                    player_name=player.name,
                    role=player.role,
                    remaining_high_mastery=rem_count,
                    remaining_champions=remaining,
                    severity=severity,
                    message=(
                        f"{tier_label} POOL DEPLETION: {player.name} ({player.team_id} {player.role.upper()}) "
                        f"has only {rem_count} high-mastery champion{'s' if rem_count != 1 else ''} left ({rem_text})"
                    ),
                )
            )

    return radar, alerts


def _summarize_comp(picks: list[Champion]) -> CompSummary:
    tags = {t for c in picks for t in c.tags}
    has_engage = "Engage" in tags
    has_frontline = "Frontline" in tags
    ap_count = sum(1 for c in picks if c.damage_type == "AP")
    ad_count = sum(1 for c in picks if c.damage_type == "AD")
    mixed_count = sum(1 for c in picks if c.damage_type == "Mixed")

    warnings: list[str] = []
    if len(picks) >= 2:
        if not has_engage:
            warnings.append("No Engage")
        if not has_frontline:
            warnings.append("No Frontline")
    if len(picks) >= 3:
        if ap_count == 0 and mixed_count == 0:
            warnings.append("Full AD")
        elif ad_count == 0 and mixed_count == 0:
            warnings.append("Full AP")

    return CompSummary(
        has_engage=has_engage,
        has_frontline=has_frontline,
        ap_count=ap_count,
        ad_count=ad_count,
        mixed_count=mixed_count,
        warnings=warnings,
    )


def _build_live_map_script(
    blue_team_id: str,
    red_team_id: str,
    blue_champs: list[Champion],
    red_champs: list[Champion],
    store: DataStore,
) -> LiveMapScript:
    """Link current BP picks + real GRID champion macro profiles & team tendencies into a 0-15m Map Script."""
    b_scout = store.scouting.get(blue_team_id)
    r_scout = store.scouting.get(red_team_id)
    macro = store.champion_macro

    def _lane_score(champs: list[Champion], role_key: str, team_tilt: float) -> float:
        matched = [c for c in champs if role_key in c.roles]
        champ_prio = 0.0
        if matched:
            champ_prio = sum(float(macro.get(c.id, {}).get("early_lane_prio", 0.0)) for c in matched) / len(matched)
        # Blend team baseline lane tilt (centered at 0.33) with live drafted champion lane prio
        return (team_tilt - 0.33) * 1.4 + champ_prio * 0.75

    b_tilt = b_scout.metrics_0_15.lane_resource_tilt if b_scout else None
    r_tilt = r_scout.metrics_0_15.lane_resource_tilt if r_scout else None

    lane_items: list[LanePrioItem] = []
    lane_edges: dict[str, float] = {}
    lane_defs: tuple[tuple[Literal["TOP", "MID", "BOT"], str, str], ...] = (
        ("TOP", "top", "top"),
        ("MID", "mid", "mid"),
        ("BOT", "bot", "bot"),
    )
    for lane_label, role_key, attr in lane_defs:
        bs = _lane_score(blue_champs, role_key, getattr(b_tilt, attr) if b_tilt else 0.33)
        rs = _lane_score(red_champs, role_key, getattr(r_tilt, attr) if r_tilt else 0.33)
        diff = round(bs - rs, 3)
        lane_edges[lane_label] = diff
        fav: Literal["blue", "red", "even"]
        if diff >= 0.06:
            fav = "blue"
            lbl = f"{blue_team_id} Prio"
        elif diff <= -0.06:
            fav = "red"
            lbl = f"{red_team_id} Prio"
        else:
            fav = "even"
            lbl = "Even Skill Matchup"
        lane_items.append(LanePrioItem(lane=lane_label, favored_side=fav, edge_score=diff, label=lbl))

    def _obj_edge(
        metric_key: str,
        blue_team_rate: float,
        red_team_rate: float,
        lane_bonus: float,
        obj_name: str,
    ) -> ObjectiveEdge:
        b_champ_avg = (
            sum(float(macro.get(c.id, {}).get(metric_key, 0.5)) for c in blue_champs) / len(blue_champs)
            if blue_champs
            else 0.50
        )
        r_champ_avg = (
            sum(float(macro.get(c.id, {}).get(metric_key, 0.5)) for c in red_champs) / len(red_champs)
            if red_champs
            else 0.50
        )
        raw_blue = 0.50 + (blue_team_rate - red_team_rate) * 0.45 + (b_champ_avg - r_champ_avg) * 0.55 + lane_bonus * 0.15
        blue_pct = max(25, min(75, round(raw_blue * 100)))
        red_pct = 100 - blue_pct
        fav: Literal["blue", "red", "even"]
        if blue_pct >= 54:
            fav = "blue"
            summary = f"{blue_team_id} favored ({blue_pct}%) on {obj_name}"
        elif red_pct >= 54:
            fav = "red"
            summary = f"{red_team_id} favored ({red_pct}%) on {obj_name}"
        else:
            fav = "even"
            summary = f"Contested 50/50 {obj_name} skirmish"
        return ObjectiveEdge(blue_pct=blue_pct, red_pct=red_pct, favored_side=fav, summary=summary)

    b_grub_r = b_scout.metrics_0_15.voidgrubs_rate if b_scout else 0.50
    r_grub_r = r_scout.metrics_0_15.voidgrubs_rate if r_scout else 0.50
    b_drag_r = b_scout.metrics_0_15.dragons_rate if b_scout else 0.50
    r_drag_r = r_scout.metrics_0_15.dragons_rate if r_scout else 0.50

    grub_edge = _obj_edge("voidgrub_rate", b_grub_r, r_grub_r, (lane_edges["TOP"] + lane_edges["MID"]) / 2.0, "6:00 Voidgrubs")
    drag_edge = _obj_edge("first_dragon_rate", b_drag_r, r_drag_r, (lane_edges["BOT"] + lane_edges["MID"]) / 2.0, "5:30 1st Dragon")

    # Actionable pro English jungle directive
    if grub_edge.favored_side == "blue" and drag_edge.favored_side != "blue":
        jungle_call = (
            f"{blue_team_id} path bot-to-top for 6:00 Voidgrub control ({grub_edge.blue_pct}% edge); "
            f"concede 1st Dragon if {red_team_id} commits bot."
        )
    elif drag_edge.favored_side == "blue" and grub_edge.favored_side != "blue":
        jungle_call = (
            f"{blue_team_id} path top-to-bot to stack 5:30 1st Dragon ({drag_edge.blue_pct}% edge) "
            f"and punish {red_team_id}'s weak-side bot plates."
        )
    elif grub_edge.favored_side == "red":
        jungle_call = (
            f"Respect {red_team_id}'s upper-river Voidgrub setup ({grub_edge.red_pct}% edge); "
            f"{blue_team_id} should trade cross-map 1st Dragon and bot turret plates at 6:00."
        )
    else:
        jungle_call = (
            f"Balanced river prio—{blue_team_id} jungle should clear toward mid-wave prio at 3:30 "
            f"and shadow whichever sidelane hits level-6 spike first."
        )

    return LiveMapScript(
        lane_prio=lane_items,
        voidgrub_edge=grub_edge,
        first_dragon_edge=drag_edge,
        jungle_call=jungle_call,
    )


def evaluate_draft(req: DraftStateRequest, store: DataStore) -> DraftEvaluateResponse:
    if req.blue_team_id not in store.teams:
        raise DraftValidationError(f"Unknown blue_team_id: {req.blue_team_id}")
    if req.red_team_id not in store.teams:
        raise DraftValidationError(f"Unknown red_team_id: {req.red_team_id}")
    if len(req.actions) > len(PRO_DRAFT_SEQUENCE):
        raise DraftValidationError(
            f"Too many draft actions ({len(req.actions)}); maximum is {len(PRO_DRAFT_SEQUENCE)}."
        )

    fearless_locked = compute_fearless_locked(req.previous_games, req.current_game)
    fearless_set = set(fearless_locked)

    blue_bans: list[str] = []
    red_bans: list[str] = []
    blue_picks: list[str] = []
    red_picks: list[str] = []
    used_in_game: set[str] = set()

    for idx, action in enumerate(req.actions):
        expected = PRO_DRAFT_SEQUENCE[idx]
        if action.champion_id not in store.champions:
            raise DraftValidationError(f"Step {idx}: Unknown champion_id '{action.champion_id}'.")
        if action.phase != expected.phase or action.side != expected.side or action.action_type != expected.action_type:
            raise DraftValidationError(
                f"Step {idx}: Expected {expected.phase}/{expected.side}/{expected.action_type}, "
                f"got {action.phase}/{action.side}/{action.action_type}."
            )
        if action.champion_id in fearless_set:
            raise DraftValidationError(
                f"Step {idx}: '{action.champion_id}' is Fearless Locked from a previous game."
            )
        if action.champion_id in used_in_game:
            raise DraftValidationError(
                f"Step {idx}: '{action.champion_id}' has already been banned or picked in Game {req.current_game}."
            )

        used_in_game.add(action.champion_id)
        if action.side == "blue" and action.action_type == "ban":
            blue_bans.append(action.champion_id)
        elif action.side == "red" and action.action_type == "ban":
            red_bans.append(action.champion_id)
        elif action.side == "blue" and action.action_type == "pick":
            blue_picks.append(action.champion_id)
        else:
            red_picks.append(action.champion_id)

    completed_steps = len(req.actions)
    is_complete = completed_steps == len(PRO_DRAFT_SEQUENCE)
    next_slot = None if is_complete else PRO_DRAFT_SEQUENCE[completed_steps]

    unavailable = fearless_set | used_in_game
    blue_players = store.players_by_team.get(req.blue_team_id, [])
    red_players = store.players_by_team.get(req.red_team_id, [])

    blue_radar, blue_alerts = _evaluate_player_pools(blue_players, "blue", unavailable)
    red_radar, red_alerts = _evaluate_player_pools(red_players, "red", unavailable)
    # Instant Demo coaches C9 when present, otherwise Blue.
    coached_side = req.coached_side or ("red" if req.red_team_id == "C9" else "blue")
    if coached_side == "blue":
        opponent_team_id, opponent_players, opponent_picks = req.red_team_id, red_players, red_picks
    else:
        opponent_team_id, opponent_players, opponent_picks = req.blue_team_id, blue_players, blue_picks
    checkmate_pinches, next_game_cliff = analyze_checkmate_pinch(
        opponent_players=opponent_players,
        champions=store.champions,
        fearless_locked=fearless_set,
        current_bans=set(blue_bans + red_bans),
        current_picks=set(blue_picks + red_picks),
        opponent_picks=opponent_picks,
        current_game=req.current_game,
    )

    blue_champs = [store.champions[cid] for cid in blue_picks if cid in store.champions]
    red_champs = [store.champions[cid] for cid in red_picks if cid in store.champions]
    blue_comp = _summarize_comp(blue_champs)
    red_comp = _summarize_comp(red_champs)

    win_model = get_shared_win_model()
    blue_win_prob, pure_draft_prob, win_prob_ci, attribution = win_model.predict_with_ci_and_attribution(
        blue_team_id=req.blue_team_id,
        red_team_id=req.red_team_id,
        blue_picks=blue_champs,
        red_picks=red_champs,
        blue_players=blue_players,
        red_players=red_players,
        fearless_locked=fearless_set,
        champ_macro=store.champion_macro,
        include_elo=req.include_elo,
    )
    map_script = _build_live_map_script(req.blue_team_id, req.red_team_id, blue_champs, red_champs, store)

    resp = DraftEvaluateResponse(
        blue_team_id=req.blue_team_id,
        red_team_id=req.red_team_id,
        coached_side=coached_side,
        opponent_team_id=opponent_team_id,
        current_game=req.current_game,
        fearless_locked=fearless_locked,
        blue_bans=blue_bans,
        red_bans=red_bans,
        blue_picks=blue_picks,
        red_picks=red_picks,
        completed_steps=completed_steps,
        total_steps=len(PRO_DRAFT_SEQUENCE),
        is_complete=is_complete,
        next_slot=next_slot,
        blue_win_prob=blue_win_prob,
        pure_draft_blue_win_prob=pure_draft_prob,
        win_prob_ci=win_prob_ci,
        win_prob_attribution=attribution,
        blue_comp=blue_comp,
        red_comp=red_comp,
        map_script=map_script,
        draft_verdict=None,
        pool_alerts=blue_alerts + red_alerts,
        pool_radar=blue_radar + red_radar,
        checkmate_pinches=checkmate_pinches,
        next_game_cliff=next_game_cliff,
    )
    if is_complete:
        resp.draft_verdict = compute_draft_verdict(resp, coached_side=coached_side)
    return resp


def compute_draft_verdict(state: DraftEvaluateResponse, coached_side: Side = "blue") -> DraftVerdict:
    """Compute a structured Post-Draft Verdict (Grade S/A/B/C, 95% CI, Top Drivers, Win Condition)."""
    coached_team_id = state.blue_team_id if coached_side == "blue" else state.red_team_id
    opp_side: Side = "red" if coached_side == "blue" else "blue"
    opp_team_id = state.red_team_id if coached_side == "blue" else state.blue_team_id

    final_wp = state.blue_win_prob if coached_side == "blue" else round(1.0 - state.blue_win_prob, 3)
    comp = state.blue_comp if coached_side == "blue" else state.red_comp
    opp_critical = sum(1 for a in state.pool_alerts if a.side == opp_side and a.severity == "critical")
    checkmate_count = sum(
        1 for p in state.checkmate_pinches if p.severity == "CHECKMATE" and p.team_id == opp_team_id
    )

    # Calibrated coach-intuitive grading rubric aligned directly with projected win probability
    has_clean_comp = comp.has_engage and comp.has_frontline and len(comp.warnings) == 0
    grade: Literal["S", "A", "B", "C"]
    if final_wp >= 0.575 or (final_wp >= 0.550 and (opp_critical >= 1 or checkmate_count >= 1) and len(comp.warnings) == 0):
        grade = "S"
    elif final_wp >= 0.525 or (final_wp >= 0.515 and has_clean_comp):
        grade = "A"
    elif final_wp >= 0.480:
        grade = "B"
    else:
        grade = "C"

    top_drivers = state.win_prob_attribution[:3]
    win_condition = state.map_script.jungle_call

    if opp_critical >= 2:
        key_adv = (
            f"{coached_team_id} forced {opp_critical} CRITICAL pool depletions on {opp_team_id} "
            f"while securing a {final_wp * 100:.1f}% (±{state.win_prob_ci.margin_of_error:.1f}%) win projection."
        )
    elif comp.has_engage and comp.has_frontline and not comp.warnings:
        key_adv = (
            f"{coached_team_id} drafted a complete Engage + Frontline mixed-damage comp "
            f"({comp.ap_count} AP / {comp.ad_count} AD) projected at {final_wp * 100:.1f}%."
        )
    elif top_drivers:
        d0 = top_drivers[0]
        key_adv = (
            f"Primary draft edge driven by {d0.label} ({d0.delta_pct:+.1f}%): {d0.detail}."
        )
    else:
        key_adv = f"{coached_team_id} enters Game {state.current_game} with a balanced {final_wp * 100:.1f}% outlook."

    return DraftVerdict(
        grade=grade,
        coached_side=coached_side,
        coached_team_id=coached_team_id,
        final_win_prob=final_wp,
        margin_of_error=state.win_prob_ci.margin_of_error,
        top_drivers=top_drivers,
        win_condition=win_condition,
        key_advantage=key_adv,
    )
