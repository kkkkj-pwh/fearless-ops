"""Real invariant tests for win_model, checkmate_pinch, draft_engine, brief export, and API contracts."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.models.win_model import WinDeltaModel, _sigmoid  # noqa: E402
from app.schemas import (  # noqa: E402
    BriefExportRequest,
    Champion,
    DraftAction,
    DraftStateRequest,
    Player,
    PlayerChampionEntry,
    PreviousGame,
)
from app.services.brief import build_match_prep_brief  # noqa: E402
from app.services.checkmate_pinch import (  # noqa: E402
    HIGH_MASTERY_THRESHOLD,
    analyze_checkmate_pinch,
)
from app.services.data_store import get_data_store  # noqa: E402
from app.services.draft_engine import (  # noqa: E402
    PRO_DRAFT_SEQUENCE,
    DraftValidationError,
    _summarize_comp,
    compute_draft_verdict,
    compute_fearless_locked,
    evaluate_draft,
)

client = TestClient(app)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _make_champ(
    cid: str,
    roles: list[str] | None = None,
    damage_type: str = "AD",
    tags: list[str] | None = None,
    base_win_rate: float = 0.50,
) -> Champion:
    return Champion(
        id=cid,
        name=cid,
        roles=roles or ["top"],  # type: ignore[arg-type]
        tags=tags if tags is not None else ["Fighter"],
        damage_type=damage_type,  # type: ignore[arg-type]
        icon_url=f"https://ddragon.leagueoflegends.com/cdn/16.24.1/img/champion/{cid}.png",
        base_win_rate=base_win_rate,
    )


def _make_player(
    pid: str,
    team_id: str,
    role: str,
    pool: list[tuple[str, int, float, float]],
) -> Player:
    return Player(
        player_id=pid,
        name=pid,
        team_id=team_id,
        role=role,  # type: ignore[arg-type]
        champion_pool=[
            PlayerChampionEntry(champion_id=cid, games=g, win_rate=wr, mastery_score=m)
            for cid, g, wr, m in pool
        ],
    )


def _full_20_actions() -> list[dict[str, str]]:
    champs = [c["id"] for c in client.get("/api/champions").json()[:20]]
    return [
        {
            "phase": slot.phase,
            "side": slot.side,
            "action_type": slot.action_type,
            "champion_id": champs[idx],
        }
        for idx, slot in enumerate(PRO_DRAFT_SEQUENCE)
    ]


# ---------------------------------------------------------------------------
# A. win_model invariants
# ---------------------------------------------------------------------------


def test_sigmoid_bounds_monotonicity_and_symmetry() -> None:
    xs = [-1000.0, -20.0, -5.0, -1.0, 0.0, 1.0, 5.0, 20.0, 1000.0]
    vals = [_sigmoid(x) for x in xs]
    assert all(math.isfinite(v) and 0.0 < v < 1.0 for v in vals)
    assert vals == sorted(vals)
    assert math.isclose(_sigmoid(0.0), 0.5, abs_tol=1e-12)
    for x in (0.5, 2.0, 7.5, 12.0):
        assert math.isclose(_sigmoid(x) + _sigmoid(-x), 1.0, abs_tol=1e-12)


def test_win_model_prob_clamped_under_extreme_inputs() -> None:
    model = WinDeltaModel()
    blue = [_make_champ(f"B{i}", damage_type="AP", tags=["Engage", "Frontline", "CC"], base_win_rate=1.0) for i in range(5)]
    red = [_make_champ(f"R{i}", damage_type="AD", tags=[], base_win_rate=0.0) for i in range(5)]
    extreme_macro = {c.id: {"overall_win_rate": 1.0} for c in blue} | {c.id: {"overall_win_rate": 0.0} for c in red}

    for include_elo in (True, False):
        p_high = model.predict_blue_win_prob(blue, red, [], [], set(), extreme_macro, "GEN", "FLY", include_elo=include_elo)
        p_low = model.predict_blue_win_prob(red, blue, [], [], set(), extreme_macro, "FLY", "GEN", include_elo=include_elo)
        p_empty = model.predict_blue_win_prob([], [], [], [], set(), None, "C9", "FLY", include_elo=include_elo)
        for p in (p_high, p_low, p_empty):
            assert math.isfinite(p)
            assert 0.20 <= p <= 0.80


def test_win_model_eval_linear_winsorizes_at_3_sigma() -> None:
    p1, s1, c1 = WinDeltaModel._eval_linear([10.0, -10.0], [0.0, 0.0], [1.0, 1.0], [0.5, 0.5], 0.0)
    p2, s2, c2 = WinDeltaModel._eval_linear([1000.0, -1000.0], [0.0, 0.0], [1.0, 1.0], [0.5, 0.5], 0.0)
    assert s1 == [3.0, -3.0]
    assert s1 == s2
    assert c1 == c2
    assert p1 == p2


def test_win_model_meta_wr_monotonicity() -> None:
    model = WinDeltaModel()
    blue = [_make_champ("B0", damage_type="AD", tags=["Engage"])]
    red = [_make_champ("R0", damage_type="AD", tags=["Engage"])]
    wrs = [0.35, 0.45, 0.50, 0.55, 0.65]
    probs = [
        model.predict_blue_win_prob(
            blue,
            red,
            [],
            [],
            set(),
            {"B0": {"overall_win_rate": wr}, "R0": {"overall_win_rate": 0.50}},
            include_elo=False,
        )
        for wr in wrs
    ]
    assert probs == sorted(probs)
    assert probs[-1] > probs[0]


def test_win_model_elo_monotonicity_and_pure_draft_invariance() -> None:
    model = WinDeltaModel()
    ratings = model.artifact.get("team_elo_ratings") or {}
    assert len(ratings) >= 2
    low_team = min(ratings, key=ratings.get)
    high_team = max(ratings, key=ratings.get)
    assert ratings[high_team] > ratings[low_team]

    blue = [_make_champ("B0", damage_type="AP")]
    red = [_make_champ("R0", damage_type="AD")]

    p_high_elo = model.predict_blue_win_prob(blue, red, [], [], set(), None, high_team, low_team, include_elo=True)
    p_low_elo = model.predict_blue_win_prob(blue, red, [], [], set(), None, low_team, high_team, include_elo=True)
    assert p_high_elo > p_low_elo

    p_pure_a = model.predict_blue_win_prob(blue, red, [], [], set(), None, high_team, low_team, include_elo=False)
    p_pure_b = model.predict_blue_win_prob(blue, red, [], [], set(), None, low_team, high_team, include_elo=False)
    assert p_pure_a == p_pure_b


def test_win_model_ci_ordering_and_bounds() -> None:
    model = WinDeltaModel()
    store = get_data_store()
    for scen in store.scenarios:
        state_req = DraftStateRequest(
            blue_team_id=scen.blue_team_id,
            red_team_id=scen.red_team_id,
            current_game=scen.current_game,
            previous_games=scen.previous_games,
            actions=scen.current_game_actions,
        )
        state = evaluate_draft(state_req, store)
        pct = state.blue_win_prob * 100.0
        ci = state.win_prob_ci
        assert 15.0 <= ci.blue_low <= pct <= ci.blue_high <= 85.0
        assert ci.margin_of_error >= 0.8
    assert model.get_team_elo("NON_EXISTENT_TEAM") == 1500.0


def test_win_model_attribution_ordering_and_sign_consistency() -> None:
    store = get_data_store()
    scen = store.scenarios[0]
    state = evaluate_draft(
        DraftStateRequest(
            blue_team_id=scen.blue_team_id,
            red_team_id=scen.red_team_id,
            current_game=scen.current_game,
            previous_games=scen.previous_games,
            actions=scen.current_game_actions,
        ),
        store,
    )
    drivers = state.win_prob_attribution
    assert 1 <= len(drivers) <= 5
    abs_deltas = [abs(d.delta_pct) for d in drivers]
    assert abs_deltas == sorted(abs_deltas, reverse=True)
    for d in drivers:
        assert abs(d.delta_pct) >= 0.2
        assert d.side == ("blue" if d.delta_pct > 0 else "red")


def test_win_model_team_elo_fallback_for_unknown_team() -> None:
    model = WinDeltaModel()
    assert model.get_team_elo("DOES_NOT_EXIST_999") == 1500.0


def test_win_model_comp_signals_damage_balance() -> None:
    ap = _make_champ("AP1", damage_type="AP")
    ad = _make_champ("AD1", damage_type="AD")
    mx1 = _make_champ("M1", damage_type="Mixed")
    mx2 = _make_champ("M2", damage_type="Mixed")
    eng = _make_champ("E1", damage_type="AD", tags=["Engage", "Frontline", "CC"])

    assert WinDeltaModel._comp_signals([ap, ad]) == (1.0, 0.0, 0.0, 0.0)
    assert WinDeltaModel._comp_signals([mx1, mx2]) == (1.0, 0.0, 0.0, 0.0)
    assert WinDeltaModel._comp_signals([ad]) == (-0.5, 0.0, 0.0, 0.0)
    assert WinDeltaModel._comp_signals([ap]) == (-0.5, 0.0, 0.0, 0.0)
    assert WinDeltaModel._comp_signals([mx1]) == (0.25, 0.0, 0.0, 0.0)
    assert WinDeltaModel._comp_signals([eng, ap]) == (1.0, 1.0, 1.0, 1.0)


def test_win_model_predict_win_delta_bounded_signals() -> None:
    model = WinDeltaModel()
    cand = _make_champ("Cand", roles=["mid", "top"], damage_type="AP", tags=["Engage", "Frontline", "CC"])
    ally = [_make_champ("Ally", roles=["bot"], damage_type="AD", tags=[])]
    enemy = [_make_champ("Enemy", roles=["bot"], damage_type="AD", tags=[])]
    player = _make_player("P1", "T1", "mid", [("Cand", 10, 0.70, 0.85)])

    for action_type in ("pick", "ban"):
        delta, signals = model.predict_win_delta(cand, ally, enemy, [player], [player], action_type)
        assert math.isfinite(delta)
        assert -0.60 <= delta <= 0.60
        assert set(signals.keys()) == {
            "mastery",
            "dmg_balance_gain",
            "engage_gain",
            "frontline_gain",
            "cc_gain",
            "flex_bonus",
            "player_matched",
        }
        assert all(0.0 <= v <= 1.0 for v in signals.values())
        assert signals["flex_bonus"] == 1.0
        assert signals["dmg_balance_gain"] == 0.45


# ---------------------------------------------------------------------------
# B. checkmate_pinch invariants
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("locked", "expected_count", "expected_severity"),
    [
        ({"C1", "C2", "C3"}, 0, "CHECKMATE"),
        ({"C1", "C2"}, 1, "CHECKMATE"),
        ({"C1"}, 2, "PINCH_READY"),
        (set(), 3, "SAFE"),
    ],
)
def test_checkmate_pinch_severity_thresholds(
    locked: set[str],
    expected_count: int,
    expected_severity: str,
) -> None:
    champs = {f"C{i}": _make_champ(f"C{i}", roles=["mid"]) for i in range(1, 5)}
    player = _make_player(
        "MidPro",
        "OPP",
        "mid",
        [
            ("C1", 5, 0.70, 0.90),
            ("C2", 4, 0.65, 0.80),
            ("C3", 3, 0.60, HIGH_MASTERY_THRESHOLD),
            ("C4", 4, 0.40, 0.50),
        ],
    )
    pinches, _ = analyze_checkmate_pinch([player], champs, locked, set(), set(), [], current_game=5)
    assert len(pinches) == 1
    assert pinches[0].remaining_comfort_count == expected_count
    assert pinches[0].severity == expected_severity


def test_checkmate_pinch_mastery_boundary_is_inclusive_at_075() -> None:
    champs = {"At": _make_champ("At", roles=["top"]), "Below": _make_champ("Below", roles=["top"])}
    player = _make_player(
        "TopPro",
        "OPP",
        "top",
        [("At", 5, 0.70, 0.75), ("Below", 5, 0.30, 0.749)],
    )
    pinches, _ = analyze_checkmate_pinch([player], champs, set(), set(), set(), [], current_game=5)
    assert pinches[0].remaining_comfort_count == 1
    assert pinches[0].remaining_champions == ["At"]
    assert pinches[0].severity == "CHECKMATE"
    assert pinches[0].projected_opponent_wr_drop == 40.0


def test_checkmate_pinch_skips_filled_single_role_but_keeps_flex() -> None:
    champs = {
        "PureTop": _make_champ("PureTop", roles=["top"]),
        "FlexMidTop": _make_champ("FlexMidTop", roles=["mid", "top"]),
    }
    players = [
        _make_player("TopP", "OPP", "top", [("PureTop", 5, 0.6, 0.9)]),
        _make_player("MidP", "OPP", "mid", [("FlexMidTop", 5, 0.6, 0.9)]),
    ]
    pinches, _ = analyze_checkmate_pinch(
        players, champs, set(), set(), {"PureTop", "FlexMidTop"}, ["PureTop", "FlexMidTop"], current_game=5
    )
    assert [p.player_id for p in pinches] == ["MidP"]


def test_checkmate_pinch_wr_drop_non_negative_and_weighted() -> None:
    champs = {k: _make_champ(k, roles=["jng"]) for k in ("A", "B", "F1", "F2")}
    # Comfort weighted WR = (0.8*8 + 0.6*2) / 10 = 0.76
    # Fallback weighted WR = (0.4*6 + 0.6*4) / 10 = 0.48 -> drop = 28.0%
    p_drop = _make_player("J1", "OPP", "jng", [("A", 8, 0.8, 0.9), ("B", 2, 0.6, 0.8), ("F1", 6, 0.4, 0.5), ("F2", 4, 0.6, 0.4)])
    pinches, _ = analyze_checkmate_pinch([p_drop], champs, set(), set(), set(), [], current_game=5)
    assert pinches[0].projected_opponent_wr_drop == 28.0

    # When fallback WR > comfort WR, drop is clamped to 0.0
    p_no_drop = _make_player("J2", "OPP", "jng", [("A", 5, 0.4, 0.9), ("F1", 5, 0.8, 0.4)])
    pinches2, _ = analyze_checkmate_pinch([p_no_drop], champs, set(), set(), set(), [], current_game=5)
    assert pinches2[0].projected_opponent_wr_drop == 0.0


def test_checkmate_pinch_recommended_sequence_all_branches() -> None:
    champs = {k: _make_champ(k, roles=["sup"]) for k in ("C1", "C2", "FB")}
    player = _make_player("SupP", "OPP", "sup", [("C1", 5, 0.7, 0.9), ("C2", 4, 0.6, 0.8), ("FB", 3, 0.5, 0.5)])

    s_two, _ = analyze_checkmate_pinch([player], champs, set(), set(), set(), [], current_game=5)
    assert "Pick C1 + ban C2" in s_two[0].recommended_sequence

    s_one_fb, _ = analyze_checkmate_pinch([player], champs, {"C2"}, set(), set(), [], current_game=5)
    assert "Pick C1 + ban FB" in s_one_fb[0].recommended_sequence

    s_one_nofb, _ = analyze_checkmate_pinch([player], champs, {"C2", "FB"}, set(), set(), [], current_game=5)
    assert "Pick C1 in Phase 1" in s_one_nofb[0].recommended_sequence

    s_zero_fb, _ = analyze_checkmate_pinch([player], champs, {"C1", "C2"}, set(), set(), [], current_game=5)
    assert "Ban FB in Phase 2" in s_zero_fb[0].recommended_sequence

    s_zero_nofb, _ = analyze_checkmate_pinch([player], champs, {"C1", "C2", "FB"}, set(), set(), [], current_game=5)
    assert "Keep SupP off their SUP comfort pool" in s_zero_nofb[0].recommended_sequence


@pytest.mark.parametrize("current_game", [1, 2, 3, 4])
def test_next_game_cliff_emitted_in_games_1_to_4(current_game: int) -> None:
    champs = {"C1": _make_champ("C1", roles=["bot"]), "C2": _make_champ("C2", roles=["bot"])}
    player = _make_player("BotP", "OPP", "bot", [("C1", 5, 0.6, 0.9), ("C2", 5, 0.6, 0.8)])
    _, cliffs = analyze_checkmate_pinch([player], champs, set(), set(), set(), [], current_game=current_game)
    assert len(cliffs) == 1
    assert cliffs[0].startswith(f"Game {current_game + 1} cliff:")
    assert not CJK_RE.search(cliffs[0])


def test_next_game_cliff_suppressed_in_game_5_or_40_projected_locks() -> None:
    champs = {"C1": _make_champ("C1", roles=["bot"])}
    player = _make_player("BotP", "OPP", "bot", [("C1", 5, 0.6, 0.9)])
    _, cliffs_g5 = analyze_checkmate_pinch([player], champs, set(), set(), set(), [], current_game=5)
    assert cliffs_g5 == []

    forty_locks = {f"L{i}" for i in range(40)}
    _, cliffs_40 = analyze_checkmate_pinch([player], champs, forty_locks, set(), set(), [], current_game=4)
    assert cliffs_40 == []


# ---------------------------------------------------------------------------
# C. draft_engine invariants
# ---------------------------------------------------------------------------


def test_pro_draft_sequence_structure_invariants() -> None:
    assert len(PRO_DRAFT_SEQUENCE) == 20
    assert [s.step_index for s in PRO_DRAFT_SEQUENCE] == list(range(20))
    phase_counts: dict[str, int] = {}
    for s in PRO_DRAFT_SEQUENCE:
        phase_counts[s.phase] = phase_counts.get(s.phase, 0) + 1
    assert phase_counts == {"Ban1": 6, "Pick1": 6, "Ban2": 4, "Pick2": 4}
    assert sum(1 for s in PRO_DRAFT_SEQUENCE if s.side == "blue" and s.action_type == "ban") == 5
    assert sum(1 for s in PRO_DRAFT_SEQUENCE if s.side == "red" and s.action_type == "ban") == 5
    assert sum(1 for s in PRO_DRAFT_SEQUENCE if s.side == "blue" and s.action_type == "pick") == 5
    assert sum(1 for s in PRO_DRAFT_SEQUENCE if s.side == "red" and s.action_type == "pick") == 5


def test_compute_fearless_locked_filters_games_and_deduplicates() -> None:
    prev = [
        PreviousGame(game_number=3, blue_team_id="A", red_team_id="B", blue_picks=["Future1"], red_picks=["Future2"]),
        PreviousGame(game_number=1, blue_team_id="A", red_team_id="B", blue_picks=["X", "Y"], red_picks=["Y", "Z"]),
        PreviousGame(game_number=2, blue_team_id="B", red_team_id="A", blue_picks=["Z", "W"], red_picks=["V"]),
    ]
    assert compute_fearless_locked(prev, current_game=3) == ["X", "Y", "Z", "W", "V"]
    assert compute_fearless_locked(prev, current_game=1) == []


def test_evaluate_draft_rejects_unknown_team_and_champion() -> None:
    store = get_data_store()
    with pytest.raises(DraftValidationError, match="Unknown blue_team_id"):
        evaluate_draft(DraftStateRequest(blue_team_id="NOPE", red_team_id="FLY"), store)
    with pytest.raises(DraftValidationError, match="Unknown red_team_id"):
        evaluate_draft(DraftStateRequest(blue_team_id="C9", red_team_id="NOPE"), store)
    with pytest.raises(DraftValidationError, match="Unknown champion_id"):
        evaluate_draft(
            DraftStateRequest(
                blue_team_id="C9",
                red_team_id="FLY",
                actions=[DraftAction(phase="Ban1", side="blue", action_type="ban", champion_id="FakeChamp999")],
            ),
            store,
        )


def test_evaluate_draft_rejects_wrong_slot_order() -> None:
    store = get_data_store()
    valid_cid = next(iter(store.champions.keys()))
    # Step 0 expects Ban1/blue/ban
    bad_action = DraftAction(phase="Pick1", side="red", action_type="pick", champion_id=valid_cid)
    with pytest.raises(DraftValidationError, match="Expected Ban1/blue/ban"):
        evaluate_draft(DraftStateRequest(blue_team_id="C9", red_team_id="FLY", actions=[bad_action]), store)


def test_evaluate_draft_rejects_more_than_20_actions() -> None:
    store = get_data_store()
    champs = list(store.champions.keys())[:21]
    actions = [
        DraftAction(phase=slot.phase, side=slot.side, action_type=slot.action_type, champion_id=champs[i])
        for i, slot in enumerate(PRO_DRAFT_SEQUENCE)
    ]
    actions.append(DraftAction(phase="Pick2", side="red", action_type="pick", champion_id=champs[20]))
    with pytest.raises(DraftValidationError, match="Too many draft actions"):
        evaluate_draft(DraftStateRequest(blue_team_id="C9", red_team_id="FLY", actions=actions), store)


def test_evaluate_draft_game1_empty_state_invariants() -> None:
    store = get_data_store()
    state = evaluate_draft(DraftStateRequest(blue_team_id="C9", red_team_id="FLY", current_game=1), store)
    assert state.fearless_locked == []
    assert state.completed_steps == 0
    assert state.total_steps == 20
    assert state.is_complete is False
    assert state.draft_verdict is None
    assert state.next_slot == PRO_DRAFT_SEQUENCE[0]
    assert len(state.pool_radar) == 10
    assert state.map_script.voidgrub_edge.blue_pct + state.map_script.voidgrub_edge.red_pct == 100
    assert state.map_script.first_dragon_edge.blue_pct + state.map_script.first_dragon_edge.red_pct == 100


def test_summarize_comp_warning_thresholds() -> None:
    ad1 = _make_champ("AD1", damage_type="AD", tags=[])
    ad2 = _make_champ("AD2", damage_type="AD", tags=[])
    ad3 = _make_champ("AD3", damage_type="AD", tags=[])
    ap1 = _make_champ("AP1", damage_type="AP", tags=[])
    ap2 = _make_champ("AP2", damage_type="AP", tags=[])
    ap3 = _make_champ("AP3", damage_type="AP", tags=[])
    mx = _make_champ("MX1", damage_type="Mixed", tags=["Engage", "Frontline"])

    assert _summarize_comp([ad1]).warnings == []
    w2 = _summarize_comp([ad1, ad2]).warnings
    assert "No Engage" in w2 and "No Frontline" in w2 and "Full AD" not in w2
    assert "Full AD" in _summarize_comp([ad1, ad2, ad3]).warnings
    assert "Full AP" in _summarize_comp([ap1, ap2, ap3]).warnings
    assert _summarize_comp([ad1, ad2, mx]).warnings == []


def test_compute_draft_verdict_grade_rubric() -> None:
    store = get_data_store()
    base = evaluate_draft(DraftStateRequest(blue_team_id="C9", red_team_id="FLY", current_game=1), store)

    # Clear comp & no warnings
    clean_comp = _summarize_comp([_make_champ("E", damage_type="AD", tags=["Engage", "Frontline"]), _make_champ("A", damage_type="AP")])
    s_state = base.model_copy(update={"blue_win_prob": 0.58, "blue_comp": clean_comp, "pool_alerts": [], "checkmate_pinches": []})
    assert compute_draft_verdict(s_state, "blue").grade == "S"

    a_state = base.model_copy(update={"blue_win_prob": 0.52, "blue_comp": clean_comp})
    assert compute_draft_verdict(a_state, "blue").grade == "A"

    b_state = base.model_copy(update={"blue_win_prob": 0.49, "blue_comp": clean_comp})
    assert compute_draft_verdict(b_state, "blue").grade == "B"

    c_state = base.model_copy(update={"blue_win_prob": 0.45, "blue_comp": clean_comp})
    assert compute_draft_verdict(c_state, "blue").grade == "C"

    # Red side mirrors probability (1 - blue_win_prob)
    red_s = base.model_copy(update={"blue_win_prob": 0.41, "red_comp": clean_comp})
    v_red = compute_draft_verdict(red_s, "red")
    assert v_red.grade == "S"
    assert v_red.coached_team_id == "FLY"
    assert v_red.final_win_prob == 0.59


# ---------------------------------------------------------------------------
# D. brief export invariants
# ---------------------------------------------------------------------------


def test_brief_export_game1_contains_required_sections_and_english_only() -> None:
    store = get_data_store()
    brief = build_match_prep_brief(
        BriefExportRequest(blue_team_id="C9", red_team_id="FLY", current_game=1, previous_games=[], actions=[], alpha=0.6),
        store,
    )
    md = brief.markdown
    for heading in (
        "## 1. BO5 Fearless Draft Overview",
        "## Series Fearless Lock Timeline",
        "## Blue vs. Red Draft Tendencies",
        "## 2. Opponent Macro Scouting",
        "## 3. Champion Pool Depletion Alerts",
        "## 4. Dual-Axis AI Draft Recommendations",
    ):
        assert heading in md
    assert "Global Fearless Locked (0 Champions)**: None" in md
    assert not CJK_RE.search(md)
    assert brief.summary["fearless_locked_count"] == 0


def test_brief_export_completed_20_step_draft() -> None:
    resp = client.post(
        "/api/brief/export",
        json={
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "current_game": 1,
            "previous_games": [],
            "actions": _full_20_actions(),
            "alpha": 0.5,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "Current game draft is complete (20/20 steps)." in body["markdown"]
    assert body["summary"]["top_recommendations"] == []
    assert not CJK_RE.search(body["markdown"])


def test_brief_export_summary_matches_evaluated_state() -> None:
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    resp = client.post(
        "/api/brief/export",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
            "alpha": 0.6,
        },
    )
    assert resp.status_code == 200
    summary = resp.json()["summary"]
    assert summary["blue_team_id"] == state["blue_team_id"]
    assert summary["red_team_id"] == state["red_team_id"]
    assert summary["current_game"] == state["current_game"]
    assert summary["fearless_locked_count"] == len(state["fearless_locked"])
    assert summary["alert_count"] == len(state["pool_alerts"])
    expected_pinches = sum(1 for p in state["checkmate_pinches"] if p["severity"] in ("CHECKMATE", "PINCH_READY"))
    assert summary["checkmate_pinch_count"] == expected_pinches


def test_brief_export_markdown_tables_have_consistent_columns() -> None:
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    md = client.post(
        "/api/brief/export",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
        },
    ).json()["markdown"]

    table_blocks: list[list[str]] = []
    current: list[str] = []
    for line in md.splitlines():
        if line.startswith("|") and line.endswith("|"):
            current.append(line)
        elif current:
            table_blocks.append(current)
            current = []
    if current:
        table_blocks.append(current)

    assert len(table_blocks) >= 2
    for block in table_blocks:
        pipe_counts = {row.count("|") for row in block}
        assert len(pipe_counts) == 1


# ---------------------------------------------------------------------------
# E. API health, 404, 422, 400 & query invariants
# ---------------------------------------------------------------------------


def test_api_health_exact_schema_and_types() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    expected_keys = {
        "status",
        "version",
        "patch_version",
        "champions_loaded",
        "teams_loaded",
        "players_loaded",
        "scouting_loaded",
        "scenarios_loaded",
        "grid_series_parsed",
        "grid_valid_games",
    }
    assert set(body.keys()) == expected_keys
    assert body["status"] == "ok"
    assert isinstance(body["version"], str) and body["version"]
    assert isinstance(body["patch_version"], str) and body["patch_version"]
    for k in expected_keys - {"status", "version", "patch_version"}:
        assert isinstance(body[k], int) and body[k] > 0


def test_api_404_for_missing_resources() -> None:
    assert client.get("/api/scouting/NO_SUCH_TEAM").status_code == 404
    assert client.get("/api/demo/instant", params={"scenario_id": "missing-id"}).status_code == 404
    assert client.post("/api/demo/instant", json={"scenario_id": "missing-id"}).status_code == 404
    assert client.post("/api/draft/audit-pro-pick", json={"scenario_id": "missing-id"}).status_code == 404
    assert (
        client.post(
            "/api/data/import-match",
            json={
                "team_id": "NO_SUCH_TEAM",
                "gd15": 100,
                "first_blood": False,
                "voidgrubs_secured": 2,
                "dragons_secured": 1,
                "lane_resource_tilt": {"top": 0.33, "mid": 0.33, "bot": 0.34},
            },
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/api/draft/evaluate", {"blue_team_id": "C9", "red_team_id": "FLY", "current_game": 0}),
        ("/api/draft/evaluate", {"blue_team_id": "C9", "red_team_id": "FLY", "current_game": 6}),
        ("/api/draft/recommend", {"blue_team_id": "C9", "red_team_id": "FLY", "alpha": -0.1}),
        ("/api/draft/recommend", {"blue_team_id": "C9", "red_team_id": "FLY", "alpha": 1.1}),
        ("/api/draft/recommend", {"blue_team_id": "C9", "red_team_id": "FLY", "top_k": 0}),
        ("/api/draft/recommend", {"blue_team_id": "C9", "red_team_id": "FLY", "top_k": 21}),
        (
            "/api/data/import-match",
            {
                "team_id": "C9",
                "gd15": 0,
                "first_blood": True,
                "voidgrubs_secured": 7,
                "dragons_secured": 1,
                "lane_resource_tilt": {"top": 0.33, "mid": 0.33, "bot": 0.34},
            },
        ),
        (
            "/api/data/import-match",
            {
                "team_id": "C9",
                "gd15": 0,
                "first_blood": True,
                "voidgrubs_secured": 2,
                "dragons_secured": 5,
                "lane_resource_tilt": {"top": 0.33, "mid": 0.33, "bot": 0.34},
            },
        ),
    ],
)
def test_api_422_pydantic_validation_errors(path: str, payload: dict) -> None:
    assert client.post(path, json=payload).status_code == 422


@pytest.mark.parametrize(
    "path",
    [
        "/api/draft/evaluate",
        "/api/draft/recommend",
        "/api/draft/ghost-move",
        "/api/draft/verdict",
        "/api/brief/export",
    ],
)
def test_api_400_on_unknown_team_across_draft_endpoints(path: str) -> None:
    resp = client.post(path, json={"blue_team_id": "UNKNOWN_X", "red_team_id": "FLY", "current_game": 1})
    assert resp.status_code == 400
    assert "Unknown blue_team_id" in resp.json()["detail"]


def test_api_champions_filters_and_case_insensitive_search() -> None:
    mid_champs = client.get("/api/champions", params={"role": "mid"}).json()
    assert len(mid_champs) > 0
    assert all("mid" in c["roles"] for c in mid_champs)

    rell_ci = client.get("/api/champions", params={"search": "rElL"}).json()
    assert any(c["id"] == "Rell" for c in rell_ci)

    assert client.get("/api/champions", params={"search": "zzzz_no_such_champ_999"}).json() == []
    assert client.get("/api/champions", params={"role": "coach"}).status_code == 422


def test_api_recommend_alpha_extremes_and_ordering() -> None:
    for alpha in (0.0, 0.5, 1.0):
        resp = client.post(
            "/api/draft/recommend",
            json={"blue_team_id": "C9", "red_team_id": "FLY", "current_game": 1, "alpha": alpha, "top_k": 4},
        )
        assert resp.status_code == 200
        items = resp.json()["recommendations"]
        assert len(items) == 4
        scores = [i["composite_score"] for i in items]
        assert scores == sorted(scores, reverse=True)
        for item in items:
            assert 0.0 <= item["composite_score"] <= 1.0
            assert 0.0 <= item["fearless_tax"] <= 1.0
            assert 2 <= len(item["reason_tags"]) <= 3


def test_api_teams_c9_first_and_roster_integrity() -> None:
    resp = client.get("/api/teams")
    assert resp.status_code == 200
    teams = resp.json()
    assert len(teams) >= 15
    assert teams[0]["id"] == "C9"
    team_ids = [t["id"] for t in teams]
    assert len(team_ids) == len(set(team_ids))
    for team in teams:
        assert len(team["players"]) == 5
        assert all(p["team_id"] == team["id"] for p in team["players"])
