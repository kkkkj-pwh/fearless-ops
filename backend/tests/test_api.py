"""End-to-end API and Fearless Draft state machine tests for FearlessOps."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services.draft_engine import PRO_DRAFT_SEQUENCE  # noqa: E402

client = TestClient(app)


def test_health_and_data_loaded() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["champions_loaded"] >= 165
    assert body["teams_loaded"] >= 4
    assert body["players_loaded"] >= 20
    assert body["scouting_loaded"] >= 4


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
    assert 0.45 <= rell["base_win_rate"] <= 0.55


def test_scouting_card_metrics_and_takeaways() -> None:
    resp = client.get("/api/scouting/FLY")
    assert resp.status_code == 200
    card = resp.json()
    assert card["team_id"] == "FLY"
    m = card["metrics_0_15"]
    assert 0.0 <= m["voidgrubs_rate"] <= 1.0
    assert 0.0 <= m["dragons_rate"] <= 1.0
    assert abs(m["lane_resource_tilt"]["top"] + m["lane_resource_tilt"]["mid"] + m["lane_resource_tilt"]["bot"] - 1.0) < 0.01
    assert len(card["counter_takeaways"]) == 3


def test_instant_demo_c9_vs_fly_game3() -> None:
    resp = client.get("/api/demo/instant")
    assert resp.status_code == 200
    demo = resp.json()
    assert "Cloud9 vs. FlyQuest (BO5 Game 3)" in demo["title"]
    assert demo["draft_state"]["current_game"] == 3
    # 10 * (3 - 1) = 20 champions locked from Games 1 & 2
    assert len(demo["draft_state"]["fearless_locked"]) == 20
    assert demo["draft_state"]["completed_steps"] == 6
    assert demo["draft_state"]["next_slot"]["phase"] == "Pick1"
    assert demo["draft_state"]["next_slot"]["side"] == "blue"
    assert demo["draft_state"]["next_slot"]["action_type"] == "pick"
    # Pool Depletion Alerts: calibrated to 2-3 CRITICAL and 2-3 WATCHLIST on Game 3
    alerts = demo["draft_state"]["pool_alerts"]
    critical_alerts = [a for a in alerts if a["severity"] == "critical"]
    watchlist_alerts = [a for a in alerts if a["severity"] == "watchlist"]
    assert 2 <= len(critical_alerts) <= 3, f"Expected 2-3 CRITICAL alerts, got {len(critical_alerts)}"
    assert 2 <= len(watchlist_alerts) <= 3, f"Expected 2-3 WATCHLIST alerts, got {len(watchlist_alerts)}"
    assert all(a["remaining_high_mastery"] <= 1 for a in critical_alerts)
    assert all(a["remaining_high_mastery"] == 2 for a in watchlist_alerts)
    # Recommendations populated with 2-3 reason tags and excluding locked/banned champs
    recs = demo["recommendations"]["recommendations"]
    assert len(recs) == 5
    unavailable = set(demo["draft_state"]["fearless_locked"]) | set(demo["draft_state"]["blue_bans"]) | set(demo["draft_state"]["red_bans"])
    for item in recs:
        assert item["champion_id"] not in unavailable
        assert 2 <= len(item["reason_tags"]) <= 3


def test_draft_rejects_fearless_locked_and_duplicates() -> None:
    demo = client.get("/api/demo/instant").json()
    locked_champ = demo["draft_state"]["fearless_locked"][0]
    bad_actions = demo["current_game_actions"] + [
        {"phase": "Pick1", "side": "blue", "action_type": "pick", "champion_id": locked_champ}
    ]
    resp = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "current_game": 3,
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
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "current_game": 3,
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


def test_dual_axis_recommend_alpha_and_brief_export() -> None:
    demo = client.get("/api/demo/instant").json()
    payload = {
        "blue_team_id": "C9",
        "red_team_id": "FLY",
        "current_game": 3,
        "previous_games": demo["previous_games"],
        "actions": demo["current_game_actions"],
    }
    r_win = client.post("/api/draft/recommend", json={**payload, "alpha": 1.0, "top_k": 5})
    r_tax = client.post("/api/draft/recommend", json={**payload, "alpha": 0.0, "top_k": 5})
    assert r_win.status_code == 200
    assert r_tax.status_code == 200
    assert r_win.json()["alpha"] == 1.0
    assert r_tax.json()["alpha"] == 0.0

    brief = client.post("/api/brief/export", json={**payload, "alpha": 0.6})
    assert brief.status_code == 200
    body = brief.json()
    assert "FlyQuest" in body["markdown"]
    assert "POOL DEPLETION" in body["markdown"]
    assert body["summary"]["fearless_locked_count"] == 20

    # Ensure zero Chinese characters in English judge-facing outputs
    import re

    cjk_pattern = re.compile(r"[\u4e00-\u9fff]")
    assert not cjk_pattern.search(body["markdown"]), "Brief markdown must be 100% English"
    for item in r_win.json()["recommendations"] + r_tax.json()["recommendations"]:
        for tag in item["reason_tags"]:
            assert not cjk_pattern.search(tag), f"Reason tag contains CJK: {tag}"
    for alert in demo["draft_state"]["pool_alerts"]:
        assert not cjk_pattern.search(alert["message"]), f"Alert contains CJK: {alert['message']}"
    for takeaway in demo["red_scouting"]["counter_takeaways"] + demo["blue_scouting"]["counter_takeaways"]:
        assert not cjk_pattern.search(takeaway), f"Scouting takeaway contains CJK: {takeaway}"


def test_brief_export_includes_series_fearless_lock_timeline() -> None:
    demo = client.get("/api/demo/instant").json()
    brief = client.post(
        "/api/brief/export",
        json={
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "current_game": 3,
            "previous_games": demo["previous_games"],
            "actions": demo["current_game_actions"],
        },
    )

    assert brief.status_code == 200
    markdown = brief.json()["markdown"]
    assert "## Series Fearless Lock Timeline" in markdown
    assert "| Game | Blue Side Locked Champions | Red Side Locked Champions |" in markdown
    assert "| Game 1 | K'Sante, Viego, Azir, Varus, Rell | Renekton, Skarner, Orianna, Kai'Sa, Rakan |" in markdown
    assert "| Game 2 | Rumble, Zyra, Cassiopeia, Kalista, Renata Glasc | Jax, Sejuani, Ahri, Jinx, Nautilus |" in markdown

    import re

    cjk_pattern = re.compile(r"[\u4e00-\u9fff]")
    assert not cjk_pattern.search(markdown), "Brief markdown must be 100% English"


def test_transparency_and_grid_match_idempotent_reset() -> None:
    # Start from clean Instant Demo baseline
    demo = client.get("/api/demo/instant").json()
    assert demo["red_scouting"]["sample_games"] == 32

    meta_resp = client.get("/api/meta/transparency")
    assert meta_resp.status_code == 200
    meta = meta_resp.json()
    assert meta["champions_count"] >= 165
    assert len(meta["feature_weights"]) >= 5
    assert abs(sum(w["importance_pct"] for w in meta["feature_weights"]) - 100.0) <= 1.0
    assert "alpha" in meta["fearless_tax_formula"]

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
    assert first_card["sample_games"] == 33
    assert "1 Dragon" in first_card["counter_takeaways"][0]
    assert "1 Dragons" not in first_card["counter_takeaways"][0]
    assert "5 Voidgrubs" in first_card["counter_takeaways"][0]

    # Second import with identical match_id must be strictly idempotent (stays at 33, no duplicate logs)
    second = client.post("/api/data/import-match", json=payload)
    assert second.status_code == 200
    second_card = second.json()["updated_scouting"]
    assert second_card["sample_games"] == 33
    grid_mentions = [t for t in second_card["counter_takeaways"] if "GRID-LTA-2026-W8-DEMO" in t]
    assert len(grid_mentions) == 1

    # Calling /api/demo/instant must clear in-memory imports and restore baseline (32)
    reset_demo = client.get("/api/demo/instant").json()
    assert reset_demo["red_scouting"]["sample_games"] == 32
    assert all("GRID-LTA-2026-W8-DEMO" not in t for t in reset_demo["red_scouting"]["counter_takeaways"])


def test_bo5_game5_40_locked_stress_test() -> None:
    """Stress test Game 5 with 40 high-frequency champions locked (exhausting multiple pools to 0)."""
    import re

    cjk_pattern = re.compile(r"[\u4e00-\u9fff]")

    previous_games = [
        {
            "game_number": 1,
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "winner_team_id": "C9",
            "blue_picks": ["KSante", "Viego", "Azir", "Varus", "Rell"],
            "red_picks": ["Renekton", "Skarner", "Orianna", "Kaisa", "Rakan"],
        },
        {
            "game_number": 2,
            "blue_team_id": "FLY",
            "red_team_id": "C9",
            "winner_team_id": "FLY",
            "blue_picks": ["Rumble", "Zyra", "Cassiopeia", "Kalista", "Renata"],
            "red_picks": ["Jax", "Sejuani", "Ahri", "Jinx", "Nautilus"],
        },
        {
            "game_number": 3,
            "blue_team_id": "C9",
            "red_team_id": "FLY",
            "winner_team_id": "C9",
            "blue_picks": ["Gnar", "Vi", "Sylas", "Ezreal", "Alistar"],
            "red_picks": ["Urgot", "Ivern", "Hwei", "Zeri", "Bard"],
        },
        {
            "game_number": 4,
            "blue_team_id": "FLY",
            "red_team_id": "C9",
            "winner_team_id": "FLY",
            "blue_picks": ["Mordekaiser", "Lillia", "Taliyah", "Ashe", "Braum"],
            "red_picks": ["Aatrox", "XinZhao", "Yone", "Xayah", "Leona"],
        },
    ]

    base_payload = {
        "blue_team_id": "C9",
        "red_team_id": "FLY",
        "current_game": 5,
        "previous_games": previous_games,
        "actions": [],
    }

    eval_resp = client.post("/api/draft/evaluate", json=base_payload)
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert len(eval_data["fearless_locked"]) == 40
    # Confirm multiple players are exhausted to 0 high-mastery champions without errors
    zero_left = [p for p in eval_data["pool_radar"] if p["remaining_high_mastery"] == 0]
    assert len(zero_left) >= 4

    rec_resp = client.post("/api/draft/recommend", json={**base_payload, "alpha": 0.5, "top_k": 5})
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    assert len(rec_data["recommendations"]) == 5
    locked_set = set(eval_data["fearless_locked"])
    for item in rec_data["recommendations"]:
        assert item["champion_id"] not in locked_set
        assert 0.0 <= item["fearless_tax"] <= 1.0
        assert 0.0 <= item["fearless_tax"] * 100.0 <= 100.0
        for tag in item["reason_tags"]:
            assert not cjk_pattern.search(tag)

    brief_resp = client.post("/api/brief/export", json={**base_payload, "alpha": 0.5})
    assert brief_resp.status_code == 200
    brief_data = brief_resp.json()
    assert brief_data["summary"]["fearless_locked_count"] == 40
    assert not cjk_pattern.search(brief_data["markdown"])
