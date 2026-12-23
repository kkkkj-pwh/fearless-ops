"""End-to-end API, Real GRID Data, Map Script, Audit Pro Pick, and Fearless Draft tests."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services.draft_engine import PRO_DRAFT_SEQUENCE  # noqa: E402

client = TestClient(app)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def test_health_and_real_grid_data_loaded() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["champions_loaded"] >= 165
    assert body["teams_loaded"] >= 15
    assert body["players_loaded"] >= 75
    assert body["scouting_loaded"] >= 15
    assert body["scenarios_loaded"] >= 3
    assert body["grid_series_parsed"] >= 500
    assert body["grid_valid_games"] >= 1000


def test_champions_schema_and_rell_contract() -> None:
    resp = client.get("/api/champions", params={"search": "Rell"})
    assert resp.status_code == 200
    items = resp.json()
    rell = next(c for c in items if c["id"] == "Rell")
    assert set(rell.keys()) == {
        "id",
        "name",
        "roles",
        "tags",
        "damage_type",
        "icon_url",
        "base_win_rate",
    }
    assert rell["roles"] == ["sup", "jng"]
    assert rell["tags"] == ["Engage", "Frontline", "CC"]
    assert rell["damage_type"] == "AP"
    assert rell["icon_url"].startswith("https://ddragon.leagueoflegends.com/cdn/")
    assert rell["icon_url"].endswith("/img/champion/Rell.png")


def test_scouting_card_real_grid_metrics_coverage_and_side_tendencies() -> None:
    resp = client.get("/api/scouting/C9")
    assert resp.status_code == 200
    card = resp.json()
    assert card["team_id"] == "C9"
    assert card["sample_games"] >= 50
    m = card["metrics_0_15"]
    assert 0.0 <= m["voidgrubs_rate"] <= 1.0
    assert 0.0 <= m["dragons_rate"] <= 1.0
    assert abs(m["lane_resource_tilt"]["top"] + m["lane_resource_tilt"]["mid"] + m["lane_resource_tilt"]["bot"] - 1.0) <= 0.02
    assert len(card["counter_takeaways"]) == 3
    assert card["metric_coverage"]["gd15_games"] > 0
    assert card["side_tendencies"]["blue_games"] > 0
    assert card["side_tendencies"]["red_games"] > 0
    assert len(card["evidence_series_ids"]) >= 1
    for t in card["counter_takeaways"]:
        assert not CJK_RE.search(t)


def test_scenarios_and_instant_demo_real_c9_bo5() -> None:
    sc_resp = client.get("/api/scenarios")
    assert sc_resp.status_code == 200
    scenarios = sc_resp.json()
    assert len(scenarios) >= 3
    assert any("C9" in (s["blue_team_id"], s["red_team_id"]) for s in scenarios)

    demo_resp = client.get("/api/demo/instant")
    assert demo_resp.status_code == 200
    demo = demo_resp.json()
    state = demo["draft_state"]
    assert state["current_game"] >= 3
    assert len(state["fearless_locked"]) == 10 * (state["current_game"] - 1)
    assert state["completed_steps"] == 6
    assert state["next_slot"]["phase"] == "Pick1"
    assert state["next_slot"]["side"] == "blue"
    assert state["next_slot"]["action_type"] == "pick"

    # Verify Live 0-15m Map Script
    ms = state["map_script"]
    assert len(ms["lane_prio"]) == 3
    assert ms["voidgrub_edge"]["blue_pct"] + ms["voidgrub_edge"]["red_pct"] == 100
    assert ms["first_dragon_edge"]["blue_pct"] + ms["first_dragon_edge"]["red_pct"] == 100
    assert not CJK_RE.search(ms["jungle_call"])

    # Verify POST /api/demo/instant scenario switch
    alt_id = scenarios[1]["scenario_id"]
    post_demo = client.post("/api/demo/instant", json={"scenario_id": alt_id})
    assert post_demo.status_code == 200
    assert post_demo.json()["scenario_id"] == alt_id

    # Verify recommendations exclude locked/banned champs and are 100% English
    recs = demo["recommendations"]["recommendations"]
    assert len(recs) == 5
    unavailable = set(state["fearless_locked"]) | set(state["blue_bans"]) | set(state["red_bans"])
    for item in recs:
        assert item["champion_id"] not in unavailable
        assert 0.0 <= item["fearless_tax"] <= 1.0
        assert 2 <= len(item["reason_tags"]) <= 3
        for tag in item["reason_tags"]:
            assert not CJK_RE.search(tag)


def test_audit_actual_pro_pick_endpoint() -> None:
    scenarios = client.get("/api/scenarios").json()
    first_id = scenarios[0]["scenario_id"]
    resp = client.post("/api/draft/audit-pro-pick", json={"scenario_id": first_id, "alpha": 0.6})
    assert resp.status_code == 200
    audit = resp.json()
    assert audit["scenario_id"] == first_id
    assert audit["actual_outcome"] in ("WIN", "LOSS")
    assert audit["actual_pick"]
    assert audit["recommended_pick"]
    assert isinstance(audit["win_prob_delta"], float)
    assert isinstance(audit["fearless_tax_delta"], float)
    assert not CJK_RE.search(audit["verdict"])


def test_draft_rejects_fearless_locked_and_duplicates() -> None:
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    locked_champ = state["fearless_locked"][0]
    bad_actions = demo["current_game_actions"] + [
        {"phase": "Pick1", "side": "blue", "action_type": "pick", "champion_id": locked_champ}
    ]
    resp = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": bad_actions,
        },
    )
    assert resp.status_code == 400
    assert "Fearless Locked" in resp.json()["detail"]

    dup_champ = demo["current_game_actions"][0]["champion_id"]
    dup_actions = demo["current_game_actions"] + [
        {"phase": "Pick1", "side": "blue", "action_type": "pick", "champion_id": dup_champ}
    ]
    resp_dup = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": dup_actions,
        },
    )
    assert resp_dup.status_code == 400
    assert "already been banned or picked" in resp_dup.json()["detail"]


def test_full_20_step_draft_completion() -> None:
    champs = [c["id"] for c in client.get("/api/champions").json()[:20]]
    actions = [
        {
            "phase": slot.phase,
            "side": slot.side,
            "action_type": slot.action_type,
            "champion_id": champs[idx],
        }
        for idx, slot in enumerate(PRO_DRAFT_SEQUENCE)
    ]
    resp = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "current_game": 1,
            "previous_games": [],
            "actions": actions,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_complete"] is True
    assert body["next_slot"] is None
    assert len(body["blue_bans"]) == 5
    assert len(body["red_bans"]) == 5
    assert len(body["blue_picks"]) == 5
    assert len(body["red_picks"]) == 5


def test_brief_export_includes_timeline_and_side_tendencies() -> None:
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    payload = {
        "blue_team_id": state["blue_team_id"],
        "red_team_id": state["red_team_id"],
        "current_game": state["current_game"],
        "previous_games": demo["previous_games"],
        "actions": demo["current_game_actions"],
        "alpha": 0.6,
    }
    brief = client.post("/api/brief/export", json=payload)
    assert brief.status_code == 200
    md = brief.json()["markdown"]
    assert "## Series Fearless Lock Timeline" in md
    assert "## Blue vs. Red Draft Tendencies" in md
    assert "GRID Series Provenance" in md
    assert not CJK_RE.search(md)


def test_transparency_and_grid_match_idempotent_reset() -> None:
    demo = client.get("/api/demo/instant").json()
    base_fly_games = client.get("/api/scouting/FLY").json()["sample_games"]

    for endpoint in ("/api/meta/transparency", "/api/model/transparency"):
        meta_resp = client.get(endpoint)
        assert meta_resp.status_code == 200
        meta = meta_resp.json()
        assert meta["total_grid_series"] >= 500
        assert meta["total_grid_games"] >= 1000
        assert meta["train_games"] > 0 and meta["test_games"] > 0
        assert meta["holdout_metrics"]["roc_auc"] > 0.50
        assert "ablation" in meta and "roc_auc_delta" in meta["ablation"]
        assert len(meta["feature_weights"]) >= 5

    payload = {
        "match_id": "GRID-LTA-2026-W8-DEMO",
        "team_id": "FLY",
        "opponent_team_id": "C9",
        "gd15": 1850,
        "first_blood": True,
        "voidgrubs_secured": 5,
        "dragons_secured": 1,
        "lane_resource_tilt": {"top": 0.42, "mid": 0.34, "bot": 0.24},
    }
    first = client.post("/api/data/import-match", json=payload)
    assert first.status_code == 200
    first_card = first.json()["updated_scouting"]
    assert first_card["sample_games"] == base_fly_games + 1
    assert "1 Dragon" in first_card["counter_takeaways"][0]
    assert "1 Dragons" not in first_card["counter_takeaways"][0]

    second = client.post("/api/data/import-match", json=payload)
    assert second.status_code == 200
    second_card = second.json()["updated_scouting"]
    assert second_card["sample_games"] == base_fly_games + 1

    client.get("/api/demo/instant")
    assert client.get("/api/scouting/FLY").json()["sample_games"] == base_fly_games


def test_bo5_game5_40_locked_stress_test() -> None:
    """Verify real Game 5 with 40 locked champions never raises HTTP 500 or div-by-zero."""
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    assert len(state["fearless_locked"]) == 40

    payload = {
        "blue_team_id": state["blue_team_id"],
        "red_team_id": state["red_team_id"],
        "current_game": 5,
        "previous_games": demo["previous_games"],
        "actions": [],
    }
    eval_resp = client.post("/api/draft/evaluate", json=payload)
    assert eval_resp.status_code == 200
    rec_resp = client.post("/api/draft/recommend", json={**payload, "alpha": 0.5, "top_k": 5})
    assert rec_resp.status_code == 200
    locked_set = set(eval_resp.json()["fearless_locked"])
    for item in rec_resp.json()["recommendations"]:
        assert item["champion_id"] not in locked_set
        assert 0.0 <= item["fearless_tax"] <= 1.0
        for tag in item["reason_tags"]:
            assert not CJK_RE.search(tag)

    brief_resp = client.post("/api/brief/export", json={**payload, "alpha": 0.5})
    assert brief_resp.status_code == 200
    assert not CJK_RE.search(brief_resp.json()["markdown"])


@pytest.mark.parametrize(("params", "coached_side"), [({}, "red"), ({"scenario_id": "grid-2796222-g5"}, "blue")])
def test_instant_demo_scouts_and_pinches_flyquest_when_coaching_c9(params: dict, coached_side: str) -> None:
    demo = client.get("/api/demo/instant", params=params).json()
    state = demo["draft_state"]
    assert demo[f"{coached_side}_team"]["id"] == "C9"
    assert state["coached_side"] == coached_side
    assert state["opponent_team_id"] == "FLY"
    assert {p["team_id"] for p in state["checkmate_pinches"]} == {"FLY"}


@pytest.mark.parametrize(("coached_side", "opponent_side"), [("red", "blue"), ("blue", "red")])
def test_pinch_targets_follow_coached_side_and_opponent_picks(coached_side: str, opponent_side: str) -> None:
    demo = client.get("/api/demo/instant").json()
    opponent = demo[f"{opponent_side}_scouting"]["team_id"]
    blue_pick = {"phase": "Pick1", "side": "blue", "action_type": "pick", "champion_id": "Aatrox"}
    response = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": demo["blue_team"]["id"],
            "red_team_id": demo["red_team"]["id"],
            "coached_side": coached_side,
            "current_game": demo["draft_state"]["current_game"],
            "previous_games": demo["previous_games"],
            "actions": [*demo["current_game_actions"], blue_pick],
        },
    )
    assert response.status_code == 200
    state = response.json()
    assert state["coached_side"] == coached_side
    assert state["opponent_team_id"] == opponent
    pinches = state["checkmate_pinches"]
    assert {p["team_id"] for p in pinches} == {opponent}
    assert ("top" in {p["role"] for p in pinches}) == (opponent_side == "red")
    assert any(p["severity"] in ("CHECKMATE", "PINCH_READY") for p in pinches)


@pytest.mark.parametrize(("coached_side", "opponent"), [("red", "FLY"), ("blue", "C9")])
def test_brief_matches_scouting_and_pinches_after_coach_switch(coached_side: str, opponent: str) -> None:
    demo = client.get("/api/demo/instant").json()
    scout = client.get(f"/api/scouting/{opponent}").json()
    response = client.post(
        "/api/brief/export",
        json={
            "blue_team_id": demo["blue_team"]["id"],
            "red_team_id": demo["red_team"]["id"],
            "coached_side": coached_side,
            "current_game": demo["draft_state"]["current_game"],
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
        },
    )
    assert response.status_code == 200
    markdown = response.json()["markdown"]
    assert f"Opponent Macro Scouting ({scout['team_name']}," in markdown
    assert f"| Blue Side ({opponent}) |" in markdown
    assert f"| Red Side ({opponent}) |" in markdown
    badges = [line for line in markdown.splitlines() if line.startswith(("- **[CHECKMATE]", "- **[PINCH_READY]"))]
    assert badges and all(f"({opponent} " in line for line in badges)


def test_game5_checkmate_pinches_only_include_available_champions() -> None:
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    payload = {
        "blue_team_id": state["blue_team_id"],
        "red_team_id": state["red_team_id"],
        "current_game": 5,
        "previous_games": demo["previous_games"],
        "actions": [],
    }

    response = client.post("/api/draft/evaluate", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert len(body["fearless_locked"]) == 40
    active = [
        alert for alert in body["checkmate_pinches"] if alert["severity"] in ("CHECKMATE", "PINCH_READY")
    ]
    assert active
    assert any(alert["severity"] == "CHECKMATE" for alert in active)
    assert any(alert["severity"] == "PINCH_READY" for alert in active)
    champion_names = {champion["id"]: champion["name"] for champion in client.get("/api/champions").json()}
    unavailable = set(body["fearless_locked"]) | set(body["blue_bans"]) | set(body["red_bans"])
    unavailable |= set(body["blue_picks"]) | set(body["red_picks"])
    available_names = {
        champion_name for champion_id, champion_name in champion_names.items() if champion_id not in unavailable
    }
    for alert in active:
        assert alert["severity"] == ("CHECKMATE" if alert["remaining_comfort_count"] <= 1 else "PINCH_READY")
        assert alert["remaining_comfort_count"] == len(alert["remaining_champions"])
        assert set(alert["remaining_champions"]).issubset(available_names)
        if alert["remaining_comfort_count"] == 0:
            assert alert["remaining_champions"] == []
        else:
            assert alert["remaining_champions"]
        assert 0.0 <= alert["projected_opponent_wr_drop"] <= 100.0
        assert not CJK_RE.search(alert["recommended_sequence"])


def test_game4_next_game_cliff_and_game5_suppression() -> None:
    game4 = client.get("/api/demo/instant", params={"scenario_id": "grid-3000374-g4"}).json()
    game4_response = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": game4["blue_team"]["id"],
            "red_team_id": game4["red_team"]["id"],
            "current_game": game4["draft_state"]["current_game"],
            "previous_games": game4["previous_games"],
            "actions": game4["current_game_actions"],
        },
    )
    assert game4_response.status_code == 200
    game4_body = game4_response.json()
    assert len(game4_body["fearless_locked"]) == 30
    assert game4_body["next_game_cliff"]
    assert all(not CJK_RE.search(warning) for warning in game4_body["next_game_cliff"])

    game5 = client.get("/api/demo/instant", params={"scenario_id": "grid-2825047-g5"}).json()
    game5_response = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": game5["blue_team"]["id"],
            "red_team_id": game5["red_team"]["id"],
            "current_game": game5["draft_state"]["current_game"],
            "previous_games": game5["previous_games"],
            "actions": game5["current_game_actions"],
        },
    )
    assert game5_response.status_code == 200
    assert len(game5_response.json()["fearless_locked"]) == 40
    assert game5_response.json()["next_game_cliff"] == []


def test_checkmate_brief_is_english_and_does_not_mutate_processed_scouting() -> None:
    scouting_file = BACKEND_DIR / "data" / "processed" / "teams_scouting.json"
    contents_before = scouting_file.read_bytes()
    mtime_before = scouting_file.stat().st_mtime_ns
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    payload = {
        "blue_team_id": state["blue_team_id"],
        "red_team_id": state["red_team_id"],
        "current_game": 5,
        "previous_games": demo["previous_games"],
        "actions": [],
        "alpha": 0.6,
    }

    response = client.post("/api/brief/export", json=payload)
    assert response.status_code == 200
    markdown = response.json()["markdown"]
    assert "## Checkmate Pinch Opportunities" in markdown
    assert not CJK_RE.search(markdown)
    assert scouting_file.read_bytes() == contents_before
    assert scouting_file.stat().st_mtime_ns == mtime_before


def test_ghost_move_game5_40_locked_ban_and_pick_invariants() -> None:
    """Ghost BAN & PICK never pick globally locked or duplicate champions under 40-locked Game 5."""
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    assert len(state["fearless_locked"]) == 40
    locked_set = set(state["fearless_locked"])

    # Step 0 (BAN turn in Game 5 with 40 locked)
    ban_resp = client.post(
        "/api/draft/ghost-move",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": 5,
            "previous_games": demo["previous_games"],
            "actions": [],
            "apply": True,
        },
    )
    assert ban_resp.status_code == 200
    ban_body = ban_resp.json()
    assert ban_body["action_type"] == "BAN"
    assert ban_body["champion_id"] not in locked_set

    # Step 6 (PICK turn after Ban1[6] with 40 locked)
    pick_resp = client.post(
        "/api/draft/ghost-move",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": 5,
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
            "apply": True,
        },
    )
    assert pick_resp.status_code == 200
    pick_body = pick_resp.json()
    assert pick_body["action_type"] == "PICK"
    banned_in_game = {a["champion_id"] for a in demo["current_game_actions"]}
    assert pick_body["champion_id"] not in locked_set
    assert pick_body["champion_id"] not in banned_in_game


def test_ghost_move_english_rationale_and_alternatives() -> None:
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    resp = client.post(
        "/api/draft/ghost-move",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
            "apply": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert 0 <= body["style_score"] <= 100
    assert body["side"] in ("BLUE", "RED")
    assert body["action_type"] in ("BAN", "PICK")
    assert len(body["tactical_rationale"]) > 20
    assert not CJK_RE.search(body["tactical_rationale"])
    assert len(body["alternatives"]) == 2
    for alt in body["alternatives"]:
        assert 0 <= alt["style_score"] <= 100
        assert not CJK_RE.search(alt["note"])


def test_ghost_move_apply_advances_step_without_disk_mutation() -> None:
    scouting_file = BACKEND_DIR / "data" / "processed" / "teams_scouting.json"
    mtime_before = scouting_file.stat().st_mtime_ns
    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    base_steps = state["completed_steps"]

    # Preview mode (apply=False) must NOT advance step count
    prev_resp = client.post(
        "/api/draft/ghost-move",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
            "apply": False,
        },
    )
    assert prev_resp.status_code == 200
    assert prev_resp.json()["applied"] is False
    assert prev_resp.json()["draft_state"]["completed_steps"] == base_steps

    # Apply mode (apply=True) advances step by 1 and refreshes map_script without touching disk
    apply_resp = client.post(
        "/api/draft/ghost-move",
        json={
            "blue_team_id": state["blue_team_id"],
            "red_team_id": state["red_team_id"],
            "coached_side": "blue",
            "current_game": state["current_game"],
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
            "apply": True,
        },
    )
    assert apply_resp.status_code == 200
    body = apply_resp.json()
    assert body["applied"] is True
    assert body["draft_state"]["completed_steps"] == base_steps + 1
    assert body["draft_state"]["opponent_team_id"] == state["red_team_id"]
    assert len(body["updated_actions"]) == base_steps + 1
    assert body["draft_state"]["map_script"]["jungle_call"]
    assert scouting_file.stat().st_mtime_ns == mtime_before


def test_three_tier_ablation_and_bootstrap_ci_attribution() -> None:
    meta = client.get("/api/model/transparency").json()
    tiers = meta["ablation_tiers"]
    assert len(tiers) == 3
    assert tiers[0]["roc_auc"] < tiers[1]["roc_auc"] < tiers[2]["roc_auc"]
    assert meta["bootstrap_samples"] >= 50
    assert not CJK_RE.search(meta["methodology_note"])

    demo = client.get("/api/demo/instant").json()
    state = demo["draft_state"]
    ci = state["win_prob_ci"]
    pct = state["blue_win_prob"] * 100.0
    assert ci["blue_low"] <= pct <= ci["blue_high"]
    assert 0.5 <= ci["margin_of_error"] <= 10.0
    assert 0.2 <= state["pure_draft_blue_win_prob"] <= 0.8

    drivers = state["win_prob_attribution"]
    assert 1 <= len(drivers) <= 5
    for d in drivers:
        assert d["side"] in ("blue", "red", "even")
        assert not CJK_RE.search(d["label"])
        assert not CJK_RE.search(d["detail"])


def test_draft_verdict_endpoint_and_20_step_auto_verdict() -> None:
    champs = [c["id"] for c in client.get("/api/champions").json()[:20]]
    actions = [
        {
            "phase": slot.phase,
            "side": slot.side,
            "action_type": slot.action_type,
            "champion_id": champs[idx],
        }
        for idx, slot in enumerate(PRO_DRAFT_SEQUENCE)
    ]
    eval_resp = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "coached_side": "red",
            "current_game": 1,
            "previous_games": [],
            "actions": actions,
        },
    )
    assert eval_resp.status_code == 200
    eval_body = eval_resp.json()
    assert eval_body["is_complete"] is True
    assert eval_body["draft_verdict"] is not None
    assert eval_body["draft_verdict"]["grade"] in ("S", "A", "B", "C")

    verdict_resp = client.post(
        "/api/draft/verdict",
        json={
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "current_game": 1,
            "previous_games": [],
            "actions": actions,
            "coached_side": "red",
        },
    )
    assert verdict_resp.status_code == 200
    v = verdict_resp.json()
    assert eval_body["draft_verdict"] == v
    assert v["coached_side"] == "red"
    assert v["coached_team_id"] == "FLY"
    assert v["grade"] in ("S", "A", "B", "C")
    assert v["margin_of_error"] > 0
    assert not CJK_RE.search(v["win_condition"])
    assert not CJK_RE.search(v["key_advantage"])


def test_spa_files_cannot_escape_frontend_directory(tmp_path, monkeypatch) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("SPA index", encoding="utf-8")
    (dist / "public.txt").write_text("public", encoding="utf-8")
    sibling = tmp_path / "dist-sibling"
    sibling.mkdir()
    (sibling / "secret.txt").write_text("secret", encoding="utf-8")
    (dist / "outside-link").symlink_to(sibling, target_is_directory=True)

    main_path = BACKEND_DIR / "app" / "main.py"
    original_dist = BACKEND_DIR.parent / "frontend" / "dist"
    original_exists = Path.exists
    with monkeypatch.context() as patch:
        patch.setattr(
            Path, "exists", lambda path: path in (original_dist, original_dist / "index.html") or original_exists(path)
        )
        spec = importlib.util.spec_from_file_location("spa_test_main", main_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

    monkeypatch.setattr(module, "FRONTEND_DIST", dist)
    spa_client = TestClient(module.app)
    assert spa_client.get("/public.txt").text == "public"
    assert spa_client.get("/some/client/route").text == "SPA index"
    assert spa_client.get("/api/nonexistent").status_code == 404
    assert spa_client.get("/%2e%2e/dist-sibling/secret.txt").status_code == 404
    assert spa_client.get("/outside-link/secret.txt").status_code == 404
