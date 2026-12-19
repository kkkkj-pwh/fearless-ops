"""One-click Match Prep Brief exporter (English Markdown + structured summary, v2.0 Real GRID Data)."""

from __future__ import annotations

from app.schemas import BriefExportRequest, BriefExportResponse, RecommendRequest
from app.services.data_store import DataStore
from app.services.draft_engine import evaluate_draft
from app.services.recommender import recommend_next_action


def build_match_prep_brief(req: BriefExportRequest, store: DataStore) -> BriefExportResponse:
    state = evaluate_draft(req, store)
    blue_team = store.teams[state.blue_team_id]
    red_team = store.teams[state.red_team_id]
    blue_scout = store.scouting.get(state.blue_team_id)
    red_scout = store.scouting.get(state.red_team_id)

    recs = None
    if not state.is_complete:
        rec_req = RecommendRequest(
            blue_team_id=req.blue_team_id,
            red_team_id=req.red_team_id,
            current_game=req.current_game,
            previous_games=req.previous_games,
            actions=req.actions,
            alpha=req.alpha,
            top_k=3,
        )
        recs = recommend_next_action(rec_req, store)

    title = f"FearlessOps Tactical Brief — {blue_team.name} (Blue) vs. {red_team.name} (Red) | BO5 Game {state.current_game}"
    lines: list[str] = [
        f"# {title}",
        "",
        "## 1. BO5 Fearless Draft Overview",
        f"- **Blue Side**: {blue_team.name} (`{blue_team.id}`) — Win Prob `{state.blue_win_prob * 100:.1f}%`",
        f"- **Red Side**: {red_team.name} (`{red_team.id}`) — Win Prob `{(1.0 - state.blue_win_prob) * 100:.1f}%`",
        f"- **Current Game**: Game {state.current_game} (Progress `{state.completed_steps}/{state.total_steps}`)",
        f"- **Global Fearless Locked ({len(state.fearless_locked)} Champions)**: {', '.join(state.fearless_locked) if state.fearless_locked else 'None'}",
        f"- **Blue Bans / Picks**: Bans [{', '.join(state.blue_bans) or '-'}] | Picks [{', '.join(state.blue_picks) or '-'}]",
        f"- **Red Bans / Picks**: Bans [{', '.join(state.red_bans) or '-'}] | Picks [{', '.join(state.red_picks) or '-'}]",
        f"- **Live 0-15m Map Script**: {state.map_script.jungle_call}",
        "",
    ]

    lines.extend(
        [
            "## Series Fearless Lock Timeline",
            "",
            "| Game | Blue Side Locked Champions | Red Side Locked Champions |",
            "| --- | --- | --- |",
        ]
    )
    for game in sorted(req.previous_games, key=lambda item: item.game_number):
        if game.game_number >= state.current_game:
            continue
        blue_champions = ", ".join(
            store.champions[cid].name if cid in store.champions else cid for cid in game.blue_picks
        ) or "None"
        red_champions = ", ".join(
            store.champions[cid].name if cid in store.champions else cid for cid in game.red_picks
        ) or "None"
        lines.append(f"| Game {game.game_number} | {blue_champions} | {red_champions} |")
    lines.append("")

    opponent_scout = red_scout or blue_scout
    if opponent_scout and opponent_scout.side_tendencies:
        st = opponent_scout.side_tendencies
        bfp = ", ".join(f"{c.champion_name} ({c.count})" for c in st.blue_first_picks) or "N/A"
        rfb = ", ".join(f"{c.champion_name} ({c.count})" for c in st.red_first_bans) or "N/A"
        lines.extend(
            [
                "## Blue vs. Red Draft Tendencies",
                "",
                "| Side | Games | Win Rate | Top-3 First-Rotation Priorities |",
                "| --- | --- | --- | --- |",
                f"| Blue Side ({opponent_scout.team_id}) | {st.blue_games} | {st.blue_win_rate * 100:.1f}% | B1 Picks: {bfp} |",
                f"| Red Side ({opponent_scout.team_id}) | {st.red_games} | {st.red_win_rate * 100:.1f}% | Ban1 Targets: {rfb} |",
                "",
            ]
        )

    if opponent_scout:
        m = opponent_scout.metrics_0_15
        ev_str = ", ".join(opponent_scout.evidence_series_ids[:4]) if opponent_scout.evidence_series_ids else "GRID Feed"
        lines.extend(
            [
                f"## 2. Opponent Macro Scouting ({opponent_scout.team_name}, n={opponent_scout.sample_games} GRID Games)",
                f"- **0-15 Min Objective Priority**: `{m.objective_priority}` (Voidgrubs `{m.voidgrubs_rate * 100:.1f}%` vs. 1st Dragon `{m.dragons_rate * 100:.1f}%`)",
                f"- **Avg GD@15**: `{'+' if m.gd15 >= 0 else ''}{m.gd15}` | **First Blood %**: `{m.first_blood_rate * 100:.1f}%`",
                f"- **Lane Resource Tilt**: Top `{m.lane_resource_tilt.top * 100:.0f}%` / Mid `{m.lane_resource_tilt.mid * 100:.0f}%` / Bot `{m.lane_resource_tilt.bot * 100:.0f}%`",
                f"- **GRID Series Provenance**: `{ev_str}`",
                "- **Actionable Anti-Strat Insights**:",
            ]
        )
        for idx, takeaway in enumerate(opponent_scout.counter_takeaways, start=1):
            lines.append(f"  {idx}. {takeaway}")
        lines.append("")

    lines.append(f"## 3. Champion Pool Depletion Alerts ({len(state.pool_alerts)} Active)")
    if state.pool_alerts:
        for alert in state.pool_alerts:
            badge = "CRITICAL" if alert.severity == "critical" else "WATCHLIST"
            lines.append(f"- **[{badge}]** {alert.message}")
    else:
        lines.append("- All roles across both rosters maintain healthy high-mastery depth (> 2 champions).")
    lines.append("")

    active_pinches = [
        alert for alert in state.checkmate_pinches if alert.severity in ("CHECKMATE", "PINCH_READY")
    ]
    if active_pinches:
        lines.extend(["## Checkmate Pinch Opportunities", ""])
        for alert in active_pinches:
            remaining = ", ".join(alert.remaining_champions) or "None"
            lines.append(
                f"- **[{alert.severity}]** {alert.player_name} ({alert.team_id} {alert.role.upper()}) has "
                f"{alert.remaining_comfort_count} high-mastery picks left ({remaining}); projected opponent "
                f"win-rate drop: {alert.projected_opponent_wr_drop:.1f}%. {alert.recommended_sequence}"
            )
        lines.append("")

    lines.append("## 4. Dual-Axis AI Draft Recommendations")
    if recs and recs.recommendations:
        lines.append(
            f"- Acting Side: **{recs.acting_team_id}** ({recs.acting_side.upper()} {recs.phase} {recs.action_type.upper()}), Strategy Weight `alpha={recs.alpha:.2f}`"
        )
        for rank, item in enumerate(recs.recommendations, start=1):
            lines.append(
                f"  {rank}. **{item.champion_name}** (`WinDelta {item.current_win_delta:+.3f}` | "
                f"`FearlessTax {item.fearless_tax:.2f}` | `Score {item.composite_score:.2f}`) — "
                f"{' | '.join(item.reason_tags)}"
            )
    else:
        lines.append("- Current game draft is complete (20/20 steps).")

    markdown = "\n".join(lines) + "\n"
    summary = {
        "blue_team_id": state.blue_team_id,
        "red_team_id": state.red_team_id,
        "current_game": state.current_game,
        "fearless_locked_count": len(state.fearless_locked),
        "alert_count": len(state.pool_alerts),
        "checkmate_pinch_count": len(active_pinches),
        "top_recommendations": [r.champion_id for r in recs.recommendations] if recs else [],
    }
    return BriefExportResponse(title=title, markdown=markdown, summary=summary)
