"""BO5 Fearless Draft state machine and Champion Pool Depletion Radar."""

from __future__ import annotations

from app.schemas import (
    Champion,
    CompSummary,
    DraftAction,
    DraftEvaluateResponse,
    DraftPhase,
    DraftSlot,
    DraftStateRequest,
    Player,
    PlayerPoolStatus,
    PoolDepletionAlert,
    PreviousGame,
    Side,
)
from app.services.data_store import DataStore

HIGH_MASTERY_THRESHOLD = 0.75
POOL_DEPLETION_LIMIT = 2

# Standard pro LoL 20-step BP sequence:
# Ban1[6] -> Pick1[6] -> Ban2[4] -> Pick2[4]
PRO_DRAFT_SEQUENCE: list[DraftSlot] = [
    # Ban 1 (6)
    DraftSlot(step_index=0, phase="Ban1", side="blue", action_type="ban"),
    DraftSlot(step_index=1, phase="Ban1", side="red", action_type="ban"),
    DraftSlot(step_index=2, phase="Ban1", side="blue", action_type="ban"),
    DraftSlot(step_index=3, phase="Ban1", side="red", action_type="ban"),
    DraftSlot(step_index=4, phase="Ban1", side="blue", action_type="ban"),
    DraftSlot(step_index=5, phase="Ban1", side="red", action_type="ban"),
    # Pick 1 (6): B1, R1, R2, B2, B3, R3
    DraftSlot(step_index=6, phase="Pick1", side="blue", action_type="pick"),
    DraftSlot(step_index=7, phase="Pick1", side="red", action_type="pick"),
    DraftSlot(step_index=8, phase="Pick1", side="red", action_type="pick"),
    DraftSlot(step_index=9, phase="Pick1", side="blue", action_type="pick"),
    DraftSlot(step_index=10, phase="Pick1", side="blue", action_type="pick"),
    DraftSlot(step_index=11, phase="Pick1", side="red", action_type="pick"),
    # Ban 2 (4): R4, B4, R5, B5
    DraftSlot(step_index=12, phase="Ban2", side="red", action_type="ban"),
    DraftSlot(step_index=13, phase="Ban2", side="blue", action_type="ban"),
    DraftSlot(step_index=14, phase="Ban2", side="red", action_type="ban"),
    DraftSlot(step_index=15, phase="Ban2", side="blue", action_type="ban"),
    # Pick 2 (4): R4, B4, B5, R5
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
    team_picks: set[str],
) -> tuple[list[PlayerPoolStatus], list[PoolDepletionAlert]]:
    radar: list[PlayerPoolStatus] = []
    alerts: list[PoolDepletionAlert] = []

    for player in players:
        high_mastery = [
            e.champion_id for e in player.champion_pool if e.mastery_score >= HIGH_MASTERY_THRESHOLD
        ]
        # If the team has already picked a champion in this player's pool/role, they are satisfied for this game,
        # but we still compute remaining available high-mastery pool for transparency across BO5.
        remaining = [cid for cid in high_mastery if cid not in unavailable]
        used_or_banned = [cid for cid in high_mastery if cid in unavailable]

        rem_count = len(remaining)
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

        # Trigger Pool Depletion Alert when remaining high-mastery <= 2
        if rem_count <= POOL_DEPLETION_LIMIT:
            severity = "critical" if rem_count <= 1 else "watchlist"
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

    blue_radar, blue_alerts = _evaluate_player_pools(blue_players, "blue", unavailable, set(blue_picks))
    red_radar, red_alerts = _evaluate_player_pools(red_players, "red", unavailable, set(red_picks))

    blue_champs = [store.champions[cid] for cid in blue_picks if cid in store.champions]
    red_champs = [store.champions[cid] for cid in red_picks if cid in store.champions]
    blue_comp = _summarize_comp(blue_champs)
    red_comp = _summarize_comp(red_champs)
    blue_win_prob = _estimate_blue_win_prob(blue_champs, red_champs, blue_players, red_players)

    return DraftEvaluateResponse(
        blue_team_id=req.blue_team_id,
        red_team_id=req.red_team_id,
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
        blue_comp=blue_comp,
        red_comp=red_comp,
        pool_alerts=blue_alerts + red_alerts,
        pool_radar=blue_radar + red_radar,
    )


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


def _estimate_blue_win_prob(
    blue_champs: list[Champion],
    red_champs: list[Champion],
    blue_players: list[Player],
    red_players: list[Player],
) -> float:
    def _team_score(champs: list[Champion], players: list[Player]) -> float:
        if not champs:
            return 0.50
        wr_avg = sum(c.base_win_rate for c in champs) / len(champs)
        mastery_hits = []
        for c in champs:
            best = 0.65
            for p in players:
                for e in p.champion_pool:
                    if e.champion_id == c.id and e.mastery_score > best:
                        best = e.mastery_score
            mastery_hits.append(best)
        mastery_avg = sum(mastery_hits) / len(mastery_hits)
        comp = _summarize_comp(champs)
        bonus = 0.012 * (1 if comp.has_engage else 0) + 0.012 * (1 if comp.has_frontline else 0)
        if comp.ap_count > 0 and comp.ad_count > 0:
            bonus += 0.010
        return wr_avg + (mastery_avg - 0.70) * 0.12 + bonus

    # Slight blue-side draft advantage (+0.008) when empty
    b_score = _team_score(blue_champs, blue_players) + 0.008
    r_score = _team_score(red_champs, red_players)
    prob = 0.50 + (b_score - r_score) * 2.2
    return round(max(0.25, min(0.75, prob)), 3)
