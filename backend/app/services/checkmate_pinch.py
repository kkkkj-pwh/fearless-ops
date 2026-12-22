"""Opponent comfort-pool pinch and next-game cliff analysis."""

from __future__ import annotations

from typing import Literal

from app.schemas import Champion, CheckmatePinchOpportunity, Player, PlayerChampionEntry

HIGH_MASTERY_THRESHOLD = 0.75


def _weighted_win_rate(entries: list[PlayerChampionEntry]) -> float | None:
    total_games = sum(max(entry.games, 0) for entry in entries)
    if total_games <= 0:
        return None
    return sum(entry.win_rate * max(entry.games, 0) for entry in entries) / total_games


def _champion_name(champion_id: str, champions: dict[str, Champion]) -> str:
    champion = champions.get(champion_id)
    return champion.name if champion else champion_id


def _recommended_sequence(
    player: Player,
    remaining_entries: list[PlayerChampionEntry],
    fallback_entries: list[PlayerChampionEntry],
    champions: dict[str, Champion],
) -> str:
    role_name = player.role.upper()
    remaining = sorted(remaining_entries, key=lambda e: (-e.mastery_score, -e.games, e.champion_id))
    fallback = sorted(fallback_entries, key=lambda e: (-e.mastery_score, -e.games, e.champion_id))

    if len(remaining) >= 2:
        first = _champion_name(remaining[0].champion_id, champions)
        second = _champion_name(remaining[1].champion_id, champions)
        return f"Pick {first} + ban {second} in Phase 2 to force an off-meta {role_name} pick."
    if remaining:
        pick_name = _champion_name(remaining[0].champion_id, champions)
        if fallback:
            ban_name = _champion_name(fallback[0].champion_id, champions)
            return f"Pick {pick_name} + ban {ban_name} in Phase 2 to force an off-meta {role_name} pick."
        return f"Pick {pick_name} in Phase 1 to leave {player.name} without a high-mastery {role_name} option."
    if fallback:
        ban_name = _champion_name(fallback[0].champion_id, champions)
        return f"Ban {ban_name} in Phase 2 to deny {player.name}'s best remaining {role_name} fallback."
    return f"Keep {player.name} off their {role_name} comfort pool with a Phase 2 ban."


def analyze_checkmate_pinch(
    opponent_players: list[Player],
    champions: dict[str, Champion],
    fearless_locked: set[str],
    current_bans: set[str],
    current_picks: set[str],
    opponent_picks: list[str],
    current_game: int,
) -> tuple[list[CheckmatePinchOpportunity], list[str]]:
    """Return current-game pinches and projected next-game cliffs for the red-side opponent."""
    current_unavailable = fearless_locked | current_bans | current_picks
    filled_roles = {
        champions[champion_id].roles[0]
        for champion_id in opponent_picks
        if champion_id in champions and len(champions[champion_id].roles) == 1
    }

    pinches: list[CheckmatePinchOpportunity] = []
    for player in opponent_players:
        if player.role in filled_roles:
            continue

        entries_by_id = {entry.champion_id: entry for entry in player.champion_pool}
        high_mastery = [entry for entry in entries_by_id.values() if entry.mastery_score >= HIGH_MASTERY_THRESHOLD]
        remaining_entries = [entry for entry in high_mastery if entry.champion_id not in current_unavailable]
        fallback_entries = [
            entry
            for entry in entries_by_id.values()
            if entry.mastery_score < HIGH_MASTERY_THRESHOLD and entry.champion_id not in current_unavailable
        ]
        remaining_entries.sort(key=lambda entry: (-entry.mastery_score, -entry.games, entry.champion_id))
        remaining_names = [_champion_name(entry.champion_id, champions) for entry in remaining_entries]
        remaining_count = len(remaining_entries)
        severity: Literal["CHECKMATE", "PINCH_READY", "SAFE"] = (
            "CHECKMATE" if remaining_count <= 1 else "PINCH_READY" if remaining_count == 2 else "SAFE"
        )

        comfort_baseline = _weighted_win_rate(remaining_entries or high_mastery)
        fallback_win_rate = _weighted_win_rate(fallback_entries)
        wr_drop = 0.0
        if comfort_baseline is not None and fallback_win_rate is not None:
            wr_drop = round(max(0.0, comfort_baseline - fallback_win_rate) * 100.0, 1)

        pinches.append(
            CheckmatePinchOpportunity(
                team_id=player.team_id,
                player_id=player.player_id,
                player_name=player.name,
                role=player.role,
                remaining_comfort_count=remaining_count,
                remaining_champions=remaining_names,
                severity=severity,
                recommended_sequence=_recommended_sequence(
                    player, remaining_entries, fallback_entries, champions
                ),
                projected_opponent_wr_drop=wr_drop,
            )
        )

    next_game_cliff: list[str] = []
    projected_locks = fearless_locked | current_picks
    if current_game >= 5 or len(projected_locks) >= 40:
        return pinches, next_game_cliff

    next_game = current_game + 1
    for player in opponent_players:
        high_mastery_ids = {
            entry.champion_id
            for entry in player.champion_pool
            if entry.mastery_score >= HIGH_MASTERY_THRESHOLD
        }
        remaining_count = len(high_mastery_ids - projected_locks)
        if remaining_count <= 2:
            if remaining_count == 2:
                detail = "one targeted pick will force an off-meta option"
            else:
                detail = "the high-mastery pool is already depleted"
            next_game_cliff.append(
                f"Game {next_game} cliff: {player.team_id} {player.role.upper()} {player.name} has "
                f"{remaining_count} high-mastery champions left; {detail}."
            )

    return pinches, next_game_cliff