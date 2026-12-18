"""Stream-parse official Cloud9 x JetBrains Hackathon GRID LoL event feeds.

Reads from `backend/data/raw_grid/` (gitignored, never committed) without decompressing
to disk and outputs lightweight, sanitized aggregate artifacts into `backend/data/processed/`:
  - teams_scouting.json  (20 top pro teams, 0-15m macro + coverage + Blue/Red tendencies + GRID series IDs)
  - teams.json           (20 teams roster directory)
  - players.json         (real player champion pools & Bayesian-smoothed mastery scores)
  - scouting.json        (alias/mirror of teams_scouting keyed by team_id for backward compatibility)
  - champion_macro_profiles.json (real pick/ban/presence, Blue/Red WR, GD@15, Voidgrub & 1st Dragon rates)
  - real_bo5_scenarios.json      (5 dramatic real Game 3-5 BO5 scenarios with actual pro pick & outcome)
  - demo_series.json             (default Instant Demo set to the top real Cloud9 BO5 scenario)

Also writes a gitignored training table `backend/data/raw_grid/_training_games.jsonl`
for `backend/scripts/train_win_model.py`.
"""

from __future__ import annotations

import io
import json
import os
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd
import zstandard as zstd

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_GRID_DIR = Path(os.environ.get("STL_DATA_DIR", str(ROOT_DIR / "backend" / "data" / "raw_grid")))
PROCESSED_DIR = ROOT_DIR / "backend" / "data" / "processed"
CHAMPIONS_PATH = PROCESSED_DIR / "champions.json"

ROLES_ORDER = ["top", "jng", "mid", "bot", "sup"]

# Clean short codes, regions, and brand colors for top GRID LoL pro teams
TEAM_BRANDING: dict[str, tuple[str, str, str]] = {
    "Cloud9 Kia": ("C9", "LCS / LTA North", "#00AEEF"),
    "FlyQuest": ("FLY", "LCS / LTA North", "#10B981"),
    "Team Liquid Alienware": ("TL", "LCS / LTA North", "#1E40AF"),
    "Shopify Rebellion": ("SR", "LCS / LTA North", "#84CC16"),
    "100 Thieves": ("100T", "LCS / LTA North", "#EF4444"),
    "Karmine Corp": ("KC", "LEC", "#38BDF8"),
    "Movistar KOI": ("MKOI", "LEC", "#8B5CF6"),
    "G2 Esports": ("G2", "LEC", "#F43F5E"),
    "Fnatic": ("FNC", "LEC", "#F97316"),
    "GIANTX": ("GX", "LEC", "#06B6D4"),
    "Team Vitality": ("VIT", "LEC", "#EAB308"),
    "Team Heretics": ("TH", "LEC", "#A855F7"),
    "Shifters": ("SHFT", "LEC", "#EC4899"),
    "SK Gaming": ("SK", "LEC", "#3B82F6"),
    "NONGSHIM RED FORCE": ("NS", "LCK", "#DC2626"),
    "Dplus KIA": ("DK", "LCK", "#14B8A6"),
    "Hanwha Life Esports": ("HLE", "LCK", "#F97316"),
    "KT Rolster": ("KT", "LCK", "#EF4444"),
    "Gen.G Esports": ("GEN", "LCK", "#F59E0B"),
    "T1": ("T1", "LCK", "#E11D48"),
    "BNK FearX": ("BFX", "LCK", "#FACC15"),
    "OKSavingsBank BRION": ("BRO", "LCK", "#16A34A"),
    "DRX": ("DRX", "LCK", "#2563EB"),
    "LYON": ("LYON", "LCS / LTA North", "#D97706"),
    "Disguised": ("DSG", "LCS / LTA North", "#6366F1"),
}

# Standard 20-step pro BP sequence for alignment
PRO_BP_SLOTS: list[tuple[str, str, str]] = [
    ("Ban1", "blue", "ban"), ("Ban1", "red", "ban"),
    ("Ban1", "blue", "ban"), ("Ban1", "red", "ban"),
    ("Ban1", "blue", "ban"), ("Ban1", "red", "ban"),
    ("Pick1", "blue", "pick"), ("Pick1", "red", "pick"),
    ("Pick1", "red", "pick"), ("Pick1", "blue", "pick"),
    ("Pick1", "blue", "pick"), ("Pick1", "red", "pick"),
    ("Ban2", "red", "ban"), ("Ban2", "blue", "ban"),
    ("Ban2", "red", "ban"), ("Ban2", "blue", "ban"),
    ("Pick2", "red", "pick"), ("Pick2", "blue", "pick"),
    ("Pick2", "blue", "pick"), ("Pick2", "red", "pick"),
]


def _normalize_champ_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _build_champion_lookup() -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    champs = json.loads(CHAMPIONS_PATH.read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in champs}
    lookup: dict[str, str] = {}
    for c in champs:
        lookup[_normalize_champ_key(c["id"])] = c["id"]
        lookup[_normalize_champ_key(c["name"])] = c["id"]
    # Explicit GRID/Riot display aliases
    lookup["wukong"] = "MonkeyKing"
    lookup["renataglasc"] = "Renata"
    lookup["nunuwillump"] = "Nunu"
    lookup["nunuandwillump"] = "Nunu"
    lookup["drmundo"] = "DrMundo"
    lookup["ksante"] = "KSante"
    lookup["kaisa"] = "Kaisa"
    lookup["reksai"] = "RekSai"
    lookup["belveth"] = "Belveth"
    lookup["khazix"] = "Khazix"
    lookup["chogath"] = "Chogath"
    lookup["velkoz"] = "Velkoz"
    lookup["kogmaw"] = "KogMaw"
    lookup["leblanc"] = "Leblanc"
    return lookup, by_id


def _parse_single_series(args: tuple[str, str, dict[str, str]]) -> dict[str, Any]:
    """Stream-parse one .jsonl.zst file and return per-game draft + 0-15m macro telemetry."""
    series_id, file_path, champ_lookup = args
    dctx = zstd.ZstdDecompressor()

    # Per-game telemetry keyed by GRID game_id
    games_out: dict[str, dict[str, Any]] = {}

    def _ensure_game(gid: str) -> dict[str, Any]:
        if gid not in games_out:
            games_out[gid] = {
                "game_id": gid,
                "draft_events": [],
                "first_blood_team": None,
                "first_blood_sec": None,
                "voidgrubs": Counter(),
                "first_dragon_team": None,
                "first_dragon_sec": None,
                "plates": defaultdict(lambda: Counter()),  # team_id -> Counter({'top': n, 'mid': n, 'bot': n})
                "gd15_networth": None,  # dict[team_id -> netWorth] at first event >= 900s
                "gd15_sec": None,
            }
        return games_out[gid]

    def _map_champ(raw_name: str | None) -> str | None:
        if not raw_name:
            return None
        return champ_lookup.get(_normalize_champ_key(raw_name))

    try:
        with open(file_path, "rb") as fh:
            with dctx.stream_reader(fh) as reader:
                for line in io.TextIOWrapper(reader, encoding="utf-8"):
                    if not any(
                        tok in line
                        for tok in (
                            "team-banned-character",
                            "team-picked-character",
                            "slayVoidGrub",
                            "Drake",
                            "player-killed-player",
                            "destroyTurretPlate",
                            "currentSeconds",
                        )
                    ):
                        continue
                    env = json.loads(line)
                    for ev in env.get("events", []):
                        et = ev.get("type", "")
                        ss = ev.get("seriesState") or {}
                        g_list = ss.get("games") or []
                        if not g_list:
                            continue
                        g = g_list[-1]
                        gid = g.get("id")
                        if not gid:
                            continue
                        rec = _ensure_game(gid)
                        sec = int((g.get("clock") or {}).get("currentSeconds") or 0)

                        if et == "team-banned-character":
                            cid = _map_champ((ev.get("target") or {}).get("state", {}).get("name"))
                            actor = ev.get("actor") or {}
                            side = (actor.get("state") or {}).get("side")
                            tid = str(actor.get("id") or "")
                            if cid and side in ("blue", "red"):
                                rec["draft_events"].append(("ban", side, tid, cid))
                        elif et == "team-picked-character":
                            cid = _map_champ((ev.get("target") or {}).get("state", {}).get("name"))
                            actor = ev.get("actor") or {}
                            side = (actor.get("state") or {}).get("side")
                            tid = str(actor.get("id") or "")
                            if cid and side in ("blue", "red"):
                                rec["draft_events"].append(("pick", side, tid, cid))
                        elif et == "player-killed-player":
                            if rec["first_blood_team"] is None:
                                tid = str(((ev.get("actor") or {}).get("state") or {}).get("teamId") or "")
                                if tid:
                                    rec["first_blood_team"] = tid
                                    rec["first_blood_sec"] = sec
                        elif "slayVoidGrub" in et:
                            tid = str(((ev.get("actor") or {}).get("state") or {}).get("teamId") or "")
                            if tid and sec <= 960:
                                rec["voidgrubs"][tid] += 1
                        elif "Drake" in et and "slay" in et:
                            if rec["first_dragon_team"] is None and sec <= 960:
                                tid = str(((ev.get("actor") or {}).get("state") or {}).get("teamId") or "")
                                if tid:
                                    rec["first_dragon_team"] = tid
                                    rec["first_dragon_sec"] = sec
                        elif "destroyTurretPlate" in et and et.startswith("team-"):
                            tid = str((ev.get("actor") or {}).get("id") or "")
                            if tid:
                                if "Top" in et:
                                    rec["plates"][tid]["top"] += 1
                                elif "Mid" in et:
                                    rec["plates"][tid]["mid"] += 1
                                elif "Bot" in et:
                                    rec["plates"][tid]["bot"] += 1

                        if rec["gd15_networth"] is None and sec >= 900:
                            tms = g.get("teams") or []
                            if len(tms) == 2 and all("netWorth" in tm and tm.get("id") for tm in tms):
                                rec["gd15_networth"] = {str(tm["id"]): int(tm["netWorth"]) for tm in tms}
                                rec["gd15_sec"] = sec
    except Exception as exc:
        return {"series_id": series_id, "error": str(exc), "games": {}}

    # Convert Counters / defaultdicts for pickling
    clean_games: dict[str, Any] = {}
    for gid, rec in games_out.items():
        clean_games[gid] = {
            "game_id": gid,
            "draft_events": rec["draft_events"],
            "first_blood_team": rec["first_blood_team"],
            "voidgrubs": dict(rec["voidgrubs"]),
            "first_dragon_team": rec["first_dragon_team"],
            "plates": {tid: dict(cnt) for tid, cnt in rec["plates"].items()},
            "gd15_networth": rec["gd15_networth"],
        }
    return {"series_id": series_id, "error": None, "games": clean_games}


def _clean_id(val: Any) -> str:
    if pd.isna(val):
        return ""
    s = str(val).strip()
    if s.endswith(".0"):
        s = s[:-2]
    return s


def _short_code(team_name: str, used: set[str]) -> tuple[str, str, str]:
    if team_name in TEAM_BRANDING:
        code, region, color = TEAM_BRANDING[team_name]
        used.add(code)
        return code, region, color
    words = [w for w in re.split(r"[^A-Za-z0-9]+", team_name) if w]
    cand = "".join(w[0].upper() for w in words[:3]) if len(words) >= 2 else team_name[:3].upper()
    if cand in used:
        cand = (cand + str(len(used)))[:4]
    used.add(cand)
    return cand, "Pro", "#64748B"


def _compute_mastery(games: int, wins: int) -> float:
    """Bayesian-smoothed mastery score in [0.45, 0.96] combining volume and win rate."""
    wr = (wins + 2.0) / (games + 4.0)
    vol_bonus = min(0.24, (games / 12.0) * 0.24)
    score = 0.50 + (wr - 0.50) * 0.55 + vol_bonus
    return round(max(0.45, min(0.96, score)), 3)


def main() -> None:
    t0 = time.time()
    if not RAW_GRID_DIR.exists():
        raise FileNotFoundError(f"GRID raw directory not found: {RAW_GRID_DIR}")

    champ_lookup, champs_by_id = _build_champion_lookup()

    series_df = pd.read_csv(RAW_GRID_DIR / "lol/series.csv")
    games_df = pd.read_csv(RAW_GRID_DIR / "meta/games.csv")
    rosters_df = pd.read_csv(RAW_GRID_DIR / "meta/rosters.csv")
    teams_df = pd.read_csv(RAW_GRID_DIR / "meta/teams.csv")

    valid_games = games_df[
        (games_df["title"] == "lol")
        & (games_df["session_valid"] == True)  # noqa: E712
        & (games_df["finished"] == True)  # noqa: E712
    ].copy()
    valid_games["series_id_str"] = valid_games["series_id"].astype(str)
    series_df["series_id_str"] = series_df["series_id"].astype(str)
    series_meta = series_df.set_index("series_id_str").to_dict("index")

    valid_series_ids = sorted(valid_games["series_id_str"].unique())
    tasks: list[tuple[str, str, dict[str, str]]] = []
    for sid in valid_series_ids:
        row = series_meta.get(sid)
        if not row:
            continue
        fp = RAW_GRID_DIR / row["file"]
        if fp.exists():
            tasks.append((sid, str(fp), champ_lookup))

    print(f"[ingest_grid] Streaming {len(tasks)} valid LoL GRID series ({len(valid_games)} games)...")
    parsed_by_series: dict[str, dict[str, Any]] = {}
    errors = 0
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        for res in ex.map(_parse_single_series, tasks, chunksize=8):
            if res["error"]:
                errors += 1
            parsed_by_series[res["series_id"]] = res["games"]

    print(f"[ingest_grid] Parsed {len(parsed_by_series)} series in {time.time() - t0:.1f}s (errors={errors})")

    # Build roster lookup: (series_id_str, game_id, team_id_str) -> list of (player_id, player_name, champ_id)
    lol_rosters = rosters_df[rosters_df["title"] == "lol"].copy()
    lol_rosters["series_id_str"] = lol_rosters["series_id"].astype(str)
    lol_rosters["team_id_str"] = lol_rosters["team_id"].astype(str)
    lol_rosters["player_id_str"] = lol_rosters["player_id"].astype(str)

    roster_by_game_team: dict[tuple[str, str, str], list[tuple[str, str, str]]] = defaultdict(list)
    for r in lol_rosters.itertuples(index=False):
        cid = champ_lookup.get(_normalize_champ_key(str(r.character_name)))
        if cid:
            roster_by_game_team[(r.series_id_str, str(r.game_id), r.team_id_str)].append(
                (r.player_id_str, str(r.player_name), cid)
            )

    # Select top 20 LoL teams by series_count (ensuring Cloud9 Kia, FlyQuest, Team Liquid, 100 Thieves, etc.)
    lol_teams = teams_df[teams_df["title"] == "lol"].sort_values("series_count", ascending=False)
    top_team_rows = lol_teams.head(20).to_dict("records")
    # Ensure 100 Thieves is also included if just outside top 20
    top_grid_ids = {str(r["team_id"]) for r in top_team_rows}
    extra = lol_teams[(lol_teams["name"] == "100 Thieves") & (~lol_teams["team_id"].astype(str).isin(top_grid_ids))]
    if not extra.empty:
        top_team_rows.append(extra.iloc[0].to_dict())

    used_codes: set[str] = set()
    grid_to_short: dict[str, str] = {}
    short_to_meta: dict[str, dict[str, Any]] = {}
    for row in top_team_rows:
        gid_str = str(row["team_id"])
        tname = str(row["name"])
        code, region, color = _short_code(tname, used_codes)
        grid_to_short[gid_str] = code
        short_to_meta[code] = {
            "id": code,
            "grid_team_id": gid_str,
            "name": tname,
            "short_name": code,
            "region": region,
            "primary_color": color,
        }

    # --- Aggregate team macro, side tendencies, champion macro profiles, player pools, and training rows ---
    team_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "games": 0,
            "series_ids": set(),
            "blue_games": 0,
            "blue_wins": 0,
            "red_games": 0,
            "red_wins": 0,
            "gd15_vals": [],
            "fb_games": 0,
            "fb_hits": 0,
            "grub_games": 0,
            "grub_hits": 0,
            "drag_games": 0,
            "drag_hits": 0,
            "plate_games": 0,
            "plates_top": 0,
            "plates_mid": 0,
            "plates_bot": 0,
            "blue_first_picks": Counter(),
            "red_first_bans": Counter(),
            "grub_series_ids": [],
            "fb_series_ids": [],
            "gd15_series_ids": [],
            "player_role_appearances": defaultdict(lambda: Counter()),  # role_idx -> Counter(player_id)
            "player_names": {},
            "player_champ_games": defaultdict(lambda: Counter()),  # player_id -> Counter(champ_id)
            "player_champ_wins": defaultdict(lambda: Counter()),
            "latest_lineup": None,  # (started_at, [5 player_ids])
        }
    )

    champ_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "picked": 0,
            "banned": 0,
            "wins": 0,
            "blue_games": 0,
            "blue_wins": 0,
            "red_games": 0,
            "red_wins": 0,
            "gd15_vals": [],
            "grub_games": 0,
            "grub_hits": 0,
            "drag_games": 0,
            "drag_hits": 0,
        }
    )

    training_rows: list[dict[str, Any]] = []
    valid_games_sorted = valid_games.sort_values(["started_at", "series_id", "game_number"])
    series_prev_picks: dict[str, list[str]] = defaultdict(list)

    total_valid_games = 0
    for g in valid_games_sorted.itertuples(index=False):
        sid = _clean_id(g.series_id)
        gid = str(g.game_id)
        t1_id = _clean_id(g.team1_id)
        t2_id = _clean_id(g.team2_id)
        t1_side = str(g.team1_side).lower()
        t2_side = str(g.team2_side).lower()
        winner_id = _clean_id(g.winner_team_id)

        if t1_side == "blue" and t2_side == "red":
            blue_tid, red_tid = t1_id, t2_id
        elif t2_side == "blue" and t1_side == "red":
            blue_tid, red_tid = t2_id, t1_id
        else:
            continue

        blue_won = winner_id == blue_tid
        red_won = winner_id == red_tid
        if not (blue_won or red_won):
            continue

        total_valid_games += 1
        g_tel = (parsed_by_series.get(sid) or {}).get(gid) or {}
        draft_events = g_tel.get("draft_events") or []

        blue_roster = roster_by_game_team.get((sid, gid, blue_tid), [])
        red_roster = roster_by_game_team.get((sid, gid, red_tid), [])
        blue_picks = [c for _, _, c in blue_roster]
        red_picks = [c for _, _, c in red_roster]

        # Extract bans & first-rotation tendencies from draft_events
        bans_in_game: set[str] = set()
        blue_first_pick_cid = None
        red_ban1_cids: list[str] = []
        for etype, side, tid, cid in draft_events:
            if etype == "ban":
                bans_in_game.add(cid)
                if side == "red" and len(red_ban1_cids) < 3:
                    red_ban1_cids.append(cid)
            elif etype == "pick" and side == "blue" and blue_first_pick_cid is None:
                blue_first_pick_cid = cid

        for cid in bans_in_game:
            champ_stats[cid]["banned"] += 1

        gd15_map = g_tel.get("gd15_networth")
        fb_team = g_tel.get("first_blood_team")
        grubs_map = g_tel.get("voidgrubs") or {}
        first_drag_team = g_tel.get("first_dragon_team")
        plates_map = g_tel.get("plates") or {}

        # Update champion macro profiles
        for side_label, tid, opp_tid, picks, won in (
            ("blue", blue_tid, red_tid, blue_picks, blue_won),
            ("red", red_tid, blue_tid, red_picks, red_won),
        ):
            gd15_val = (gd15_map[tid] - gd15_map[opp_tid]) if (gd15_map and tid in gd15_map and opp_tid in gd15_map) else None
            total_grubs = sum(grubs_map.values())
            my_grubs = grubs_map.get(tid, 0)
            opp_grubs = grubs_map.get(opp_tid, 0)
            for cid in picks:
                cs = champ_stats[cid]
                cs["picked"] += 1
                if won:
                    cs["wins"] += 1
                if side_label == "blue":
                    cs["blue_games"] += 1
                    if won:
                        cs["blue_wins"] += 1
                else:
                    cs["red_games"] += 1
                    if won:
                        cs["red_wins"] += 1
                if gd15_val is not None:
                    cs["gd15_vals"].append(gd15_val)
                if total_grubs > 0:
                    cs["grub_games"] += 1
                    if my_grubs > opp_grubs:
                        cs["grub_hits"] += 1
                if first_drag_team is not None:
                    cs["drag_games"] += 1
                    if first_drag_team == tid:
                        cs["drag_hits"] += 1

        # Update team scouting & player pools for tracked top teams
        for side_label, tid, opp_tid, roster, won in (
            ("blue", blue_tid, red_tid, blue_roster, blue_won),
            ("red", red_tid, blue_tid, red_roster, red_won),
        ):
            if tid not in grid_to_short:
                continue
            code = grid_to_short[tid]
            ts = team_stats[code]
            ts["games"] += 1
            ts["series_ids"].add(sid)
            if side_label == "blue":
                ts["blue_games"] += 1
                if won:
                    ts["blue_wins"] += 1
                if blue_first_pick_cid:
                    ts["blue_first_picks"][blue_first_pick_cid] += 1
            else:
                ts["red_games"] += 1
                if won:
                    ts["red_wins"] += 1
                for bcid in red_ban1_cids:
                    ts["red_first_bans"][bcid] += 1

            if gd15_map and tid in gd15_map and opp_tid in gd15_map:
                diff = gd15_map[tid] - gd15_map[opp_tid]
                ts["gd15_vals"].append(diff)
                if len(ts["gd15_series_ids"]) < 8 and sid not in ts["gd15_series_ids"]:
                    ts["gd15_series_ids"].append(sid)

            if fb_team is not None:
                ts["fb_games"] += 1
                if fb_team == tid:
                    ts["fb_hits"] += 1
                    if len(ts["fb_series_ids"]) < 8 and sid not in ts["fb_series_ids"]:
                        ts["fb_series_ids"].append(sid)

            total_grubs = sum(grubs_map.values())
            if total_grubs > 0:
                ts["grub_games"] += 1
                if grubs_map.get(tid, 0) > grubs_map.get(opp_tid, 0):
                    ts["grub_hits"] += 1
                    if len(ts["grub_series_ids"]) < 8 and sid not in ts["grub_series_ids"]:
                        ts["grub_series_ids"].append(sid)

            if first_drag_team is not None:
                ts["drag_games"] += 1
                if first_drag_team == tid:
                    ts["drag_hits"] += 1

            my_plates = plates_map.get(tid)
            if my_plates:
                ts["plate_games"] += 1
                ts["plates_top"] += my_plates.get("top", 0)
                ts["plates_mid"] += my_plates.get("mid", 0)
                ts["plates_bot"] += my_plates.get("bot", 0)

            if len(roster) == 5:
                pids = [p[0] for p in roster]
                ts["latest_lineup"] = (str(g.started_at), pids)
                for idx, (pid, pname, cid) in enumerate(roster):
                    ts["player_role_appearances"][idx][pid] += 1
                    ts["player_names"][pid] = pname
                    ts["player_champ_games"][pid][cid] += 1
                    if won:
                        ts["player_champ_wins"][pid][cid] += 1

        # Record chronological game row for train_win_model.py (strictly pre-game/draft features)
        if len(blue_picks) == 5 and len(red_picks) == 5:
            training_rows.append(
                {
                    "series_id": sid,
                    "game_id": gid,
                    "game_number": int(g.game_number),
                    "started_at": str(g.started_at),
                    "blue_team_id": grid_to_short.get(blue_tid, blue_tid),
                    "red_team_id": grid_to_short.get(red_tid, red_tid),
                    "blue_players": [p[0] for p in blue_roster],
                    "red_players": [p[0] for p in red_roster],
                    "blue_picks": blue_picks,
                    "red_picks": red_picks,
                    "fearless_locked_prior": list(series_prev_picks[sid]),
                    "blue_win": 1 if blue_won else 0,
                }
            )
        # Accumulate Fearless-locked picks within this series for subsequent games
        for cid in blue_picks + red_picks:
            if cid not in series_prev_picks[sid]:
                series_prev_picks[sid].append(cid)

    # --- Build champion_macro_profiles.json ---
    champ_macro_profiles: dict[str, Any] = {}
    for cid, champ in champs_by_id.items():
        cs = champ_stats.get(cid)
        picked = cs["picked"] if cs else 0
        banned = cs["banned"] if cs else 0
        avg_gd15 = int(round(sum(cs["gd15_vals"]) / len(cs["gd15_vals"]))) if (cs and cs["gd15_vals"]) else 0
        # Normalized early lane prio in [-1.0, 1.0] based on real GD@15
        early_prio = round(max(-1.0, min(1.0, avg_gd15 / 1500.0)), 3)
        champ_macro_profiles[cid] = {
            "champion_id": cid,
            "name": champ["name"],
            "games_picked": picked,
            "games_banned": banned,
            "pick_rate": round(picked / max(1, total_valid_games), 4),
            "ban_rate": round(banned / max(1, total_valid_games), 4),
            "presence_rate": round((picked + banned) / max(1, total_valid_games), 4),
            "overall_win_rate": round((cs["wins"] + 3.0) / (picked + 6.0), 4) if cs else champ["base_win_rate"],
            "blue_games": cs["blue_games"] if cs else 0,
            "blue_win_rate": round(cs["blue_wins"] / cs["blue_games"], 4) if (cs and cs["blue_games"] > 0) else 0.5,
            "red_games": cs["red_games"] if cs else 0,
            "red_win_rate": round(cs["red_wins"] / cs["red_games"], 4) if (cs and cs["red_games"] > 0) else 0.5,
            "avg_gd15": avg_gd15,
            "gd15_samples": len(cs["gd15_vals"]) if cs else 0,
            "voidgrub_rate": round(cs["grub_hits"] / cs["grub_games"], 3) if (cs and cs["grub_games"] > 0) else 0.5,
            "first_dragon_rate": round(cs["drag_hits"] / cs["drag_games"], 3) if (cs and cs["drag_games"] > 0) else 0.5,
            "early_lane_prio": early_prio,
        }

    # --- Build teams.json, players.json, teams_scouting.json, scouting.json ---
    teams_out: list[dict[str, Any]] = []
    players_out: list[dict[str, Any]] = []
    scouting_out: dict[str, Any] = {}

    for code, meta in short_to_meta.items():
        ts = team_stats[code]
        n_games = ts["games"]
        if n_games == 0:
            continue

        # Select latest 5-man lineup (fallback to most-frequent player per role)
        roster_pids: list[str] = []
        if ts["latest_lineup"] and len(ts["latest_lineup"][1]) == 5:
            roster_pids = list(ts["latest_lineup"][1])
        else:
            for r_idx in range(5):
                mc = ts["player_role_appearances"][r_idx].most_common(1)
                if mc:
                    roster_pids.append(mc[0][0])

        team_player_ids: list[str] = []
        for r_idx, pid in enumerate(roster_pids[:5]):
            role = ROLES_ORDER[r_idx]
            pname = ts["player_names"].get(pid, f"Player_{pid}")
            scoped_pid = f"{code.lower()}_{re.sub(r'[^a-z0-9]', '', pname.lower())}_{pid}"
            team_player_ids.append(scoped_pid)

            pool_entries = []
            for cid, g_cnt in ts["player_champ_games"][pid].most_common(12):
                w_cnt = ts["player_champ_wins"][pid].get(cid, 0)
                pool_entries.append(
                    {
                        "champion_id": cid,
                        "games": int(g_cnt),
                        "win_rate": round(w_cnt / g_cnt, 3),
                        "mastery_score": _compute_mastery(g_cnt, w_cnt),
                    }
                )
            players_out.append(
                {
                    "player_id": scoped_pid,
                    "grid_player_id": pid,
                    "name": pname,
                    "team_id": code,
                    "role": role,
                    "champion_pool": pool_entries,
                }
            )

        teams_out.append(
            {
                **meta,
                "sample_games": n_games,
                "sample_series": len(ts["series_ids"]),
                "roster": team_player_ids,
            }
        )

        # Compute real 0-15m macro metrics with explicit coverage
        avg_gd15 = int(round(sum(ts["gd15_vals"]) / len(ts["gd15_vals"]))) if ts["gd15_vals"] else 0
        fb_rate = round(ts["fb_hits"] / ts["fb_games"], 3) if ts["fb_games"] > 0 else 0.5
        grub_rate = round(ts["grub_hits"] / ts["grub_games"], 3) if ts["grub_games"] > 0 else 0.5
        drag_rate = round(ts["drag_hits"] / ts["drag_games"], 3) if ts["drag_games"] > 0 else 0.5

        total_plates = ts["plates_top"] + ts["plates_mid"] + ts["plates_bot"]
        if total_plates > 0:
            t_top = round(ts["plates_top"] / total_plates, 2)
            t_mid = round(ts["plates_mid"] / total_plates, 2)
            t_bot = round(max(0.0, 1.0 - t_top - t_mid), 2)
        else:
            t_top, t_mid, t_bot = 0.33, 0.34, 0.33

        if grub_rate - drag_rate >= 0.08:
            obj_prio = "Voidgrubs-Heavy"
        elif drag_rate - grub_rate >= 0.08:
            obj_prio = "Dragon-Focused"
        else:
            obj_prio = "Balanced-Objective"

        blue_wr = round(ts["blue_wins"] / ts["blue_games"], 3) if ts["blue_games"] > 0 else 0.5
        red_wr = round(ts["red_wins"] / ts["red_games"], 3) if ts["red_games"] > 0 else 0.5

        blue_fp_top3 = [
            {
                "champion_id": cid,
                "champion_name": champs_by_id[cid]["name"],
                "count": cnt,
                "rate": round(cnt / max(1, ts["blue_games"]), 3),
            }
            for cid, cnt in ts["blue_first_picks"].most_common(3)
        ]
        red_ban_top3 = [
            {
                "champion_id": cid,
                "champion_name": champs_by_id[cid]["name"],
                "count": cnt,
                "rate": round(cnt / max(1, ts["red_games"]), 3),
            }
            for cid, cnt in ts["red_first_bans"].most_common(3)
        ]

        # Build 3 real, data-backed English Anti-Strat Insights with GRID Series ID provenance
        strongest_lane = max([("Top", t_top), ("Mid", t_mid), ("Bot", t_bot)], key=lambda x: x[1])
        weakest_lane = min([("Top", t_top), ("Mid", t_mid), ("Bot", t_bot)], key=lambda x: x[1])
        fp_str = ", ".join(f"{x['champion_name']} ({x['count']})" for x in blue_fp_top3[:2]) or "flex picks"
        rb_str = ", ".join(f"{x['champion_name']} ({x['count']})" for x in red_ban_top3[:2]) or "meta prio"
        ev_grub = ts["grub_series_ids"][:3]
        ev_fb = ts["fb_series_ids"][:3]
        ev_gd = ts["gd15_series_ids"][:3]

        takeaways = [
            (
                f"{meta['name']} wins {grub_rate * 100:.1f}% of Voidgrub splits vs. {drag_rate * 100:.1f}% 1st Dragons "
                f"(n={ts['grub_games']} GRID games, e.g. Series {', '.join(ev_grub[:2])}); "
                f"{'contest 6:00 Grubs with top-mid prio' if grub_rate >= drag_rate else 'trade early Grubs to punish their 5:30 Dragon setups'}."
            ),
            (
                f"{meta['name']} posts {'+' if avg_gd15 >= 0 else ''}{avg_gd15} Avg GD@15 and {fb_rate * 100:.1f}% First Blood "
                f"(n={len(ts['gd15_vals'])} tracked, Series {', '.join(ev_fb[:2])}), funneling {int(strongest_lane[1] * 100)}% turret-plate pressure to {strongest_lane[0]} "
                f"while leaving {weakest_lane[0]} at {int(weakest_lane[1] * 100)}%—punish weak-side {weakest_lane[0]} before 10:00."
            ),
            (
                f"Side tendencies ({blue_wr * 100:.1f}% Blue WR vs. {red_wr * 100:.1f}% Red WR): "
                f"Blue B1 prioritizes {fp_str}, while Red Ban1 targets {rb_str} (Series {', '.join(ev_gd[:2])})."
            ),
        ]

        scouting_out[code] = {
            "team_id": code,
            "grid_team_id": meta["grid_team_id"],
            "team_name": meta["name"],
            "sample_games": n_games,
            "sample_series": len(ts["series_ids"]),
            "metrics_0_15": {
                "voidgrubs_rate": grub_rate,
                "dragons_rate": drag_rate,
                "objective_priority": obj_prio,
                "gd15": avg_gd15,
                "first_blood_rate": fb_rate,
                "lane_resource_tilt": {"top": t_top, "mid": t_mid, "bot": t_bot},
            },
            "metric_coverage": {
                "gd15_games": len(ts["gd15_vals"]),
                "first_blood_games": ts["fb_games"],
                "voidgrub_games": ts["grub_games"],
                "first_dragon_games": ts["drag_games"],
                "turret_plate_games": ts["plate_games"],
            },
            "side_tendencies": {
                "blue_games": ts["blue_games"],
                "blue_win_rate": blue_wr,
                "red_games": ts["red_games"],
                "red_win_rate": red_wr,
                "blue_first_picks": blue_fp_top3,
                "red_first_bans": red_ban_top3,
            },
            "evidence_series_ids": sorted(list(ts["series_ids"]))[-6:],
            "counter_takeaways": takeaways,
        }

    # --- Mine 5 Real Pro BO5 Game 3-5 Scenarios (prioritizing Cloud9 Kia BO5s) ---
    scenarios: list[dict[str, Any]] = []
    # Find all series with >= 4 games where BOTH teams are in our 20 tracked teams
    games_by_series = valid_games_sorted.groupby("series_id_str")
    candidate_series: list[tuple[int, str, Any]] = []
    for sid, grp in games_by_series:
        max_g = int(grp["game_number"].max())
        if max_g < 4:
            continue
        t1 = str(grp.iloc[0]["team1_id"])
        t2 = str(grp.iloc[0]["team2_id"])
        if t1 not in grid_to_short or t2 not in grid_to_short:
            continue
        c1, c2 = grid_to_short[t1], grid_to_short[t2]
        is_c9 = (c1 == "C9" or c2 == "C9")
        # Priority score: Cloud9 BO5 Game 5 in 2026 highest, then C9 BO5s, then top international Game 5s
        s_row = series_meta.get(sid, {})
        year_bonus = 20 if str(s_row.get("scheduled_start", "")).startswith("2026") else 0
        c9_bonus = 100 if is_c9 else 0
        fly_bonus = 30 if ("FLY" in (c1, c2) and is_c9) else 0
        priority = c9_bonus + fly_bonus + year_bonus + max_g * 5
        candidate_series.append((priority, sid, grp))

    candidate_series.sort(key=lambda x: x[0], reverse=True)

    for _, sid, grp in candidate_series:
        if len(scenarios) >= 5:
            break
        grp = grp.sort_values("game_number")
        # Pick the decisive late game (Game 5 if available, else Game 4 or Game 3)
        target_row = grp.iloc[-1]
        target_game_num = int(target_row["game_number"])
        target_gid = str(target_row["game_id"])
        g_tel = (parsed_by_series.get(sid) or {}).get(target_gid) or {}
        draft_events = g_tel.get("draft_events") or []
        if len(draft_events) < 10:
            continue

        t1_id, t2_id = _clean_id(target_row["team1_id"]), _clean_id(target_row["team2_id"])
        t1_side = str(target_row["team1_side"]).lower()
        blue_tid, red_tid = (t1_id, t2_id) if t1_side == "blue" else (t2_id, t1_id)
        blue_code, red_code = grid_to_short[blue_tid], grid_to_short[red_tid]
        winner_code = grid_to_short.get(_clean_id(target_row["winner_team_id"]), blue_code)

        # Build previous_games (Games 1 .. target_game_num - 1)
        prev_games = []
        locked_set: set[str] = set()
        score_counter = Counter({blue_code: 0, red_code: 0})
        valid_prev = True
        for pg in grp.itertuples(index=False):
            gnum = int(pg.game_number)
            if gnum >= target_game_num:
                continue
            pg_gid = str(pg.game_id)
            pt1, pt2 = _clean_id(pg.team1_id), _clean_id(pg.team2_id)
            pt1_side = str(pg.team1_side).lower()
            pb_tid, pr_tid = (pt1, pt2) if pt1_side == "blue" else (pt2, pt1)
            pb_code, pr_code = grid_to_short[pb_tid], grid_to_short[pr_tid]
            pw_code = grid_to_short.get(_clean_id(pg.winner_team_id), pb_code)
            score_counter[pw_code] += 1

            pb_picks = [c for _, _, c in roster_by_game_team.get((sid, pg_gid, pb_tid), [])]
            pr_picks = [c for _, _, c in roster_by_game_team.get((sid, pg_gid, pr_tid), [])]
            if len(pb_picks) != 5 or len(pr_picks) != 5:
                valid_prev = False
                break
            locked_set.update(pb_picks)
            locked_set.update(pr_picks)
            prev_games.append(
                {
                    "game_number": gnum,
                    "blue_team_id": pb_code,
                    "red_team_id": pr_code,
                    "winner_team_id": pw_code,
                    "blue_picks": pb_picks,
                    "red_picks": pr_picks,
                }
            )
        if not valid_prev or len(prev_games) != target_game_num - 1:
            continue

        # Align real Ban1 (6 bans) + actual Blue Pick 1 (step 6) to standard pro BP sequence
        # Separate real bans & picks by side while preserving exact order and excluding any Fearless-locked dupes
        blue_bans_real = [cid for et, s, _, cid in draft_events if et == "ban" and s == "blue" and cid not in locked_set]
        red_bans_real = [cid for et, s, _, cid in draft_events if et == "ban" and s == "red" and cid not in locked_set]
        blue_picks_real = [cid for et, s, _, cid in draft_events if et == "pick" and s == "blue" and cid not in locked_set]

        # Deduplicate while preserving order
        seen_curr: set[str] = set()
        def _pop_unique(lst: list[str], count: int) -> list[str]:
            out = []
            for item in lst:
                if item not in seen_curr and item not in locked_set:
                    seen_curr.add(item)
                    out.append(item)
                    if len(out) == count:
                        break
            return out

        bb3 = _pop_unique(blue_bans_real, 3)
        rb3 = _pop_unique(red_bans_real, 3)
        bp1 = _pop_unique(blue_picks_real, 1)
        if len(bb3) < 3 or len(rb3) < 3 or len(bp1) < 1:
            continue

        current_actions = [
            {"phase": "Ban1", "side": "blue", "action_type": "ban", "champion_id": bb3[0]},
            {"phase": "Ban1", "side": "red", "action_type": "ban", "champion_id": rb3[0]},
            {"phase": "Ban1", "side": "blue", "action_type": "ban", "champion_id": bb3[1]},
            {"phase": "Ban1", "side": "red", "action_type": "ban", "champion_id": rb3[1]},
            {"phase": "Ban1", "side": "blue", "action_type": "ban", "champion_id": bb3[2]},
            {"phase": "Ban1", "side": "red", "action_type": "ban", "champion_id": rb3[2]},
        ]
        actual_cid = bp1[0]
        s_row = series_meta.get(sid, {})
        event_name = str(s_row.get("event", "Pro BO5"))
        date_str = str(s_row.get("scheduled_start", ""))[:10]

        scenarios.append(
            {
                "scenario_id": f"grid-{sid}-g{target_game_num}",
                "series_id": sid,
                "title": f"{short_to_meta[blue_code]['name']} vs. {short_to_meta[red_code]['name']} ({event_name} · Game {target_game_num})",
                "event": event_name,
                "stage": str(s_row.get("stage", "Playoffs")),
                "date": date_str,
                "best_of": 5,
                "blue_team_id": blue_code,
                "red_team_id": red_code,
                "current_game": target_game_num,
                "score": dict(score_counter),
                "fearless_locked_count": len(locked_set),
                "previous_games": prev_games,
                "current_game_actions": current_actions,
                "actual_pro_pick": {
                    "step_index": 6,
                    "phase": "Pick1",
                    "side": "blue",
                    "action_type": "pick",
                    "team_id": blue_code,
                    "champion_id": actual_cid,
                    "champion_name": champs_by_id[actual_cid]["name"],
                    "game_winner_team_id": winner_code,
                    "actual_outcome": "WIN" if winner_code == blue_code else "LOSS",
                },
                "is_default": len(scenarios) == 0,
            }
        )

    # Save all processed artifacts
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "teams.json").write_text(json.dumps(teams_out, indent=2, ensure_ascii=False), encoding="utf-8")
    (PROCESSED_DIR / "players.json").write_text(json.dumps(players_out, indent=2, ensure_ascii=False), encoding="utf-8")
    (PROCESSED_DIR / "teams_scouting.json").write_text(json.dumps(scouting_out, indent=2, ensure_ascii=False), encoding="utf-8")
    (PROCESSED_DIR / "scouting.json").write_text(json.dumps(scouting_out, indent=2, ensure_ascii=False), encoding="utf-8")
    (PROCESSED_DIR / "champion_macro_profiles.json").write_text(
        json.dumps(champ_macro_profiles, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (PROCESSED_DIR / "real_bo5_scenarios.json").write_text(
        json.dumps(scenarios, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    if scenarios:
        default_sc = scenarios[0]
        demo_series = {
            "series_id": default_sc["series_id"],
            "scenario_id": default_sc["scenario_id"],
            "title": f"Instant Demo: {default_sc['title']}",
            "event": default_sc["event"],
            "date": default_sc["date"],
            "best_of": 5,
            "blue_team_id": default_sc["blue_team_id"],
            "red_team_id": default_sc["red_team_id"],
            "current_game": default_sc["current_game"],
            "score": default_sc["score"],
            "previous_games": default_sc["previous_games"],
            "current_game_actions": default_sc["current_game_actions"],
            "actual_pro_pick": default_sc["actual_pro_pick"],
        }
        (PROCESSED_DIR / "demo_series.json").write_text(
            json.dumps(demo_series, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # Save chronological training table to gitignored raw_grid/ folder
    train_path = RAW_GRID_DIR / "_training_games.jsonl"
    with open(train_path, "w", encoding="utf-8") as fh:
        for row in training_rows:
            fh.write(json.dumps(row) + "\n")

    # Summary metadata for transparency endpoint
    meta_summary = {
        "source": "Official GRID LoL Pro Event Feeds (2025-2026 LCK / LEC / LTA / LCS)",
        "total_series_parsed": len(parsed_by_series),
        "total_valid_games": total_valid_games,
        "training_games_exported": len(training_rows),
        "tracked_teams": len(teams_out),
        "tracked_players": len(players_out),
        "real_bo5_scenarios": len(scenarios),
    }
    (PROCESSED_DIR / "grid_ingestion_summary.json").write_text(
        json.dumps(meta_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"[ingest_grid] Done in {time.time() - t0:.1f}s -> {json.dumps(meta_summary)}")
    for sc in scenarios:
        ap = sc["actual_pro_pick"]
        print(
            f"  Scenario {sc['scenario_id']}: {sc['title']} | locked={sc['fearless_locked_count']} | "
            f"Actual B1={ap['champion_name']} ({ap['actual_outcome']})"
        )


if __name__ == "__main__":
    main()
