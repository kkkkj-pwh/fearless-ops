"""Fetch latest League of Legends champion static data from Riot Data Dragon.

Outputs `backend/data/processed/champions.json` with strict schema:
{
  "id": "Rell",
  "name": "Rell",
  "roles": ["sup", "jng"],
  "tags": ["Engage", "Frontline", "CC"],
  "damage_type": "AP",
  "icon_url": "https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion/Rell.png",
  "base_win_rate": 0.514
}
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import httpx

VERSIONS_URL = "https://ddragon.leagueoflegends.com/api/versions.json"
CHAMPION_URL_TMPL = "https://ddragon.leagueoflegends.com/cdn/{ver}/data/en_US/champion.json"
ICON_URL_TMPL = "https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion/{champ_id}.png"

OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "champions.json"

# Curated pro-play metadata for high-priority competitive champions.
# Remaining champions are inferred deterministically from Data Dragon tags + info stats.
PRO_OVERRIDES: dict[str, dict[str, Any]] = {
    # Top
    "KSante": {"roles": ["top"], "tags": ["Frontline", "Peel", "CC"], "damage_type": "AD", "base_win_rate": 0.518},
    "Rumble": {"roles": ["top", "mid"], "tags": ["Teamfight", "Zone", "LaneBully"], "damage_type": "AP", "base_win_rate": 0.522},
    "Renekton": {"roles": ["top"], "tags": ["Frontline", "LaneBully", "Dive"], "damage_type": "AD", "base_win_rate": 0.506},
    "Jax": {"roles": ["top", "jng"], "tags": ["Splitpush", "Dive", "Skirmisher"], "damage_type": "Mixed", "base_win_rate": 0.515},
    "Gnar": {"roles": ["top"], "tags": ["Engage", "Frontline", "Splitpush"], "damage_type": "AD", "base_win_rate": 0.511},
    "Aatrox": {"roles": ["top"], "tags": ["Frontline", "Skirmisher", "Teamfight"], "damage_type": "AD", "base_win_rate": 0.509},
    "Ornn": {"roles": ["top"], "tags": ["Engage", "Frontline", "Scaling"], "damage_type": "Mixed", "base_win_rate": 0.519},
    "Camille": {"roles": ["top", "sup"], "tags": ["Dive", "Splitpush", "Pick"], "damage_type": "AD", "base_win_rate": 0.507},
    "Jayce": {"roles": ["top", "mid"], "tags": ["Poke", "LaneBully", "Splitpush"], "damage_type": "AD", "base_win_rate": 0.498},
    "Gragas": {"roles": ["top", "jng", "mid"], "tags": ["Disengage", "Frontline", "CC"], "damage_type": "AP", "base_win_rate": 0.512},
    "Kennen": {"roles": ["top"], "tags": ["Engage", "Teamfight", "CC"], "damage_type": "AP", "base_win_rate": 0.505},
    "Mordekaiser": {"roles": ["top"], "tags": ["Frontline", "Skirmisher", "Zone"], "damage_type": "AP", "base_win_rate": 0.504},
    "Udyr": {"roles": ["top", "jng"], "tags": ["Frontline", "Skirmisher", "Zone"], "damage_type": "AP", "base_win_rate": 0.510},
    "Gwen": {"roles": ["top"], "tags": ["Splitpush", "Scaling", "Skirmisher"], "damage_type": "AP", "base_win_rate": 0.508},
    "Sion": {"roles": ["top"], "tags": ["Frontline", "Engage", "CC"], "damage_type": "AD", "base_win_rate": 0.503},
    "Ambessa": {"roles": ["top", "mid"], "tags": ["Dive", "Skirmisher", "Frontline"], "damage_type": "AD", "base_win_rate": 0.513},
    "Aurora": {"roles": ["mid", "top"], "tags": ["Teamfight", "Skirmisher", "Zone"], "damage_type": "AP", "base_win_rate": 0.516},
    # Jungle
    "Maokai": {"roles": ["jng", "sup"], "tags": ["Engage", "Frontline", "CC"], "damage_type": "AP", "base_win_rate": 0.521},
    "Sejuani": {"roles": ["jng"], "tags": ["Engage", "Frontline", "CC"], "damage_type": "AP", "base_win_rate": 0.516},
    "Vi": {"roles": ["jng"], "tags": ["Engage", "Dive", "Pick"], "damage_type": "AD", "base_win_rate": 0.512},
    "Viego": {"roles": ["jng"], "tags": ["Skirmisher", "Dive", "Carry"], "damage_type": "AD", "base_win_rate": 0.515},
    "LeeSin": {"roles": ["jng"], "tags": ["Skirmisher", "Pick", "EarlyGame"], "damage_type": "AD", "base_win_rate": 0.504},
    "XinZhao": {"roles": ["jng"], "tags": ["Skirmisher", "Dive", "EarlyGame"], "damage_type": "AD", "base_win_rate": 0.511},
    "Skarner": {"roles": ["jng", "top"], "tags": ["Engage", "Frontline", "CC"], "damage_type": "AD", "base_win_rate": 0.523},
    "Zyra": {"roles": ["jng", "sup"], "tags": ["Zone", "Poke", "CC"], "damage_type": "AP", "base_win_rate": 0.514},
    "Brand": {"roles": ["jng", "sup"], "tags": ["Teamfight", "Zone", "Carry"], "damage_type": "AP", "base_win_rate": 0.510},
    "Lillia": {"roles": ["jng"], "tags": ["Skirmisher", "Teamfight", "Scaling"], "damage_type": "AP", "base_win_rate": 0.513},
    "Nidalee": {"roles": ["jng"], "tags": ["Poke", "EarlyGame", "Skirmisher"], "damage_type": "AP", "base_win_rate": 0.502},
    "Ivern": {"roles": ["jng"], "tags": ["Utility", "Peel", "CC"], "damage_type": "AP", "base_win_rate": 0.517},
    "Nocturne": {"roles": ["jng"], "tags": ["Dive", "Pick", "Global"], "damage_type": "AD", "base_win_rate": 0.512},
    "Wukong": {"roles": ["jng", "top"], "tags": ["Engage", "Dive", "Teamfight"], "damage_type": "AD", "base_win_rate": 0.514},
    "JarvanIV": {"roles": ["jng"], "tags": ["Engage", "Dive", "EarlyGame"], "damage_type": "AD", "base_win_rate": 0.509},
    "Poppy": {"roles": ["jng", "sup", "top"], "tags": ["Disengage", "Frontline", "CC"], "damage_type": "AD", "base_win_rate": 0.519},
    "Pantheon": {"roles": ["jng", "sup", "mid"], "tags": ["EarlyGame", "Pick", "Global"], "damage_type": "AD", "base_win_rate": 0.508},
    # Mid
    "Azir": {"roles": ["mid"], "tags": ["Scaling", "Teamfight", "Waveclear"], "damage_type": "AP", "base_win_rate": 0.516},
    "Orianna": {"roles": ["mid"], "tags": ["Teamfight", "Waveclear", "Zone"], "damage_type": "AP", "base_win_rate": 0.518},
    "Ahri": {"roles": ["mid"], "tags": ["Pick", "Skirmisher", "Waveclear"], "damage_type": "AP", "base_win_rate": 0.514},
    "Corki": {"roles": ["mid", "bot"], "tags": ["Poke", "Scaling", "Waveclear"], "damage_type": "AD", "base_win_rate": 0.511},
    "Tristana": {"roles": ["mid", "bot"], "tags": ["Scaling", "LaneBully", "Splitpush"], "damage_type": "AD", "base_win_rate": 0.513},
    "Taliyah": {"roles": ["mid", "jng"], "tags": ["Zone", "Pick", "Global"], "damage_type": "AP", "base_win_rate": 0.515},
    "Yone": {"roles": ["mid", "top"], "tags": ["Dive", "Skirmisher", "Scaling"], "damage_type": "Mixed", "base_win_rate": 0.512},
    "Sylas": {"roles": ["mid", "top"], "tags": ["Skirmisher", "Dive", "Teamfight"], "damage_type": "AP", "base_win_rate": 0.510},
    "LeBlanc": {"roles": ["mid"], "tags": ["Pick", "Assassin", "EarlyGame"], "damage_type": "AP", "base_win_rate": 0.505},
    "Syndra": {"roles": ["mid"], "tags": ["Pick", "LaneBully", "Waveclear"], "damage_type": "AP", "base_win_rate": 0.513},
    "Hwei": {"roles": ["mid", "bot"], "tags": ["Poke", "Waveclear", "Zone"], "damage_type": "AP", "base_win_rate": 0.511},
    "Neeko": {"roles": ["mid", "sup"], "tags": ["Engage", "Teamfight", "CC"], "damage_type": "AP", "base_win_rate": 0.510},
    "Smolder": {"roles": ["mid", "bot", "top"], "tags": ["Scaling", "Poke", "Waveclear"], "damage_type": "Mixed", "base_win_rate": 0.509},
    "Viktor": {"roles": ["mid"], "tags": ["Scaling", "Zone", "Waveclear"], "damage_type": "AP", "base_win_rate": 0.514},
    "Cassiopeia": {"roles": ["mid", "top"], "tags": ["Scaling", "Zone", "Skirmisher"], "damage_type": "AP", "base_win_rate": 0.512},
    "Galio": {"roles": ["mid", "sup"], "tags": ["Frontline", "Global", "CC"], "damage_type": "AP", "base_win_rate": 0.515},
    "Akali": {"roles": ["mid", "top"], "tags": ["Assassin", "Skirmisher", "Dive"], "damage_type": "AP", "base_win_rate": 0.504},
    "Lucian": {"roles": ["bot", "mid"], "tags": ["LaneBully", "EarlyGame", "Skirmisher"], "damage_type": "AD", "base_win_rate": 0.508},
    # Bot (ADC)
    "Varus": {"roles": ["bot", "top"], "tags": ["Poke", "LaneBully", "CC"], "damage_type": "Mixed", "base_win_rate": 0.515},
    "Kaisa": {"roles": ["bot"], "tags": ["Dive", "Hypercarry", "Skirmisher"], "damage_type": "Mixed", "base_win_rate": 0.516},
    "Xayah": {"roles": ["bot"], "tags": ["Disengage", "Hypercarry", "Teamfight"], "damage_type": "AD", "base_win_rate": 0.512},
    "Ezreal": {"roles": ["bot"], "tags": ["Poke", "Skirmisher", "SafeLane"], "damage_type": "Mixed", "base_win_rate": 0.509},
    "Jinx": {"roles": ["bot"], "tags": ["Hypercarry", "Scaling", "Teamfight"], "damage_type": "AD", "base_win_rate": 0.517},
    "Kalista": {"roles": ["bot"], "tags": ["LaneBully", "EarlyGame", "Objective"], "damage_type": "AD", "base_win_rate": 0.511},
    "Zeri": {"roles": ["bot", "mid"], "tags": ["Hypercarry", "Scaling", "Teamfight"], "damage_type": "AD", "base_win_rate": 0.513},
    "Ashe": {"roles": ["bot", "sup"], "tags": ["Engage", "Utility", "LaneBully"], "damage_type": "AD", "base_win_rate": 0.516},
    "Jhin": {"roles": ["bot"], "tags": ["Pick", "Utility", "Poke"], "damage_type": "AD", "base_win_rate": 0.514},
    "Senna": {"roles": ["bot", "sup"], "tags": ["Scaling", "Utility", "Poke"], "damage_type": "AD", "base_win_rate": 0.512},
    "Ziggs": {"roles": ["bot", "mid"], "tags": ["Poke", "Waveclear", "Siege"], "damage_type": "AP", "base_win_rate": 0.515},
    "Caitlyn": {"roles": ["bot"], "tags": ["LaneBully", "Siege", "Poke"], "damage_type": "AD", "base_win_rate": 0.509},
    "Aphelios": {"roles": ["bot"], "tags": ["Hypercarry", "Scaling", "Teamfight"], "damage_type": "AD", "base_win_rate": 0.506},
    "MissFortune": {"roles": ["bot"], "tags": ["Teamfight", "LaneBully", "Zone"], "damage_type": "AD", "base_win_rate": 0.513},
    "Draven": {"roles": ["bot"], "tags": ["LaneBully", "EarlyGame", "Carry"], "damage_type": "AD", "base_win_rate": 0.508},
    # Support
    "Rell": {"roles": ["sup", "jng"], "tags": ["Engage", "Frontline", "CC"], "damage_type": "AP", "base_win_rate": 0.514},
    "Nautilus": {"roles": ["sup"], "tags": ["Engage", "Frontline", "CC"], "damage_type": "AP", "base_win_rate": 0.513},
    "Leona": {"roles": ["sup"], "tags": ["Engage", "Frontline", "CC"], "damage_type": "AP", "base_win_rate": 0.516},
    "Alistar": {"roles": ["sup"], "tags": ["Engage", "Frontline", "Peel"], "damage_type": "AP", "base_win_rate": 0.512},
    "Rakan": {"roles": ["sup"], "tags": ["Engage", "Peel", "CC"], "damage_type": "AP", "base_win_rate": 0.517},
    "Braum": {"roles": ["sup"], "tags": ["Peel", "Frontline", "Disengage"], "damage_type": "AP", "base_win_rate": 0.515},
    "Renata": {"roles": ["sup"], "tags": ["Disengage", "Peel", "Utility"], "damage_type": "AP", "base_win_rate": 0.516},
    "Bard": {"roles": ["sup"], "tags": ["Pick", "Utility", "Roam"], "damage_type": "AP", "base_win_rate": 0.514},
    "Thresh": {"roles": ["sup"], "tags": ["Pick", "Peel", "CC"], "damage_type": "AP", "base_win_rate": 0.509},
    "Nami": {"roles": ["sup"], "tags": ["Utility", "Peel", "LaneBully"], "damage_type": "AP", "base_win_rate": 0.513},
    "Lulu": {"roles": ["sup"], "tags": ["Peel", "Utility", "Scaling"], "damage_type": "AP", "base_win_rate": 0.512},
    "Karma": {"roles": ["sup", "mid"], "tags": ["Poke", "Utility", "LaneBully"], "damage_type": "AP", "base_win_rate": 0.509},
    "Milio": {"roles": ["sup"], "tags": ["Peel", "Utility", "Scaling"], "damage_type": "AP", "base_win_rate": 0.514},
    "TahmKench": {"roles": ["sup", "top"], "tags": ["Peel", "Frontline", "SafeLane"], "damage_type": "AP", "base_win_rate": 0.511},
    "Blitzcrank": {"roles": ["sup"], "tags": ["Pick", "Engage", "CC"], "damage_type": "AP", "base_win_rate": 0.507},
    "Pyke": {"roles": ["sup"], "tags": ["Pick", "Assassin", "Roam"], "damage_type": "AD", "base_win_rate": 0.506},
}


def _infer_roles(dd_tags: list[str], info: dict[str, Any]) -> list[str]:
    primary = dd_tags[0] if dd_tags else "Fighter"
    secondary = dd_tags[1] if len(dd_tags) > 1 else ""
    roles: list[str] = []

    if primary == "Marksman":
        roles.append("bot")
    elif primary == "Support":
        roles.append("sup")
    elif primary == "Mage":
        roles.append("mid")
        if secondary == "Support":
            roles.append("sup")
    elif primary == "Assassin":
        roles.append("mid" if info.get("magic", 0) >= info.get("attack", 0) else "jng")
    elif primary == "Tank":
        roles.append("top" if info.get("attack", 0) >= 4 else "sup")
        if secondary == "Fighter":
            roles.append("jng")
    elif primary == "Fighter":
        roles.append("top")
        if secondary in ("Assassin", "Tank"):
            roles.append("jng")
    else:
        roles.append("mid")

    # Deduplicate preserving order
    return list(dict.fromkeys(roles))


def _infer_tactical_tags(dd_tags: list[str]) -> list[str]:
    mapping = {
        "Tank": ["Frontline", "Engage", "CC"],
        "Fighter": ["Skirmisher", "Frontline", "Dive"],
        "Mage": ["Waveclear", "Zone", "Teamfight"],
        "Assassin": ["Assassin", "Pick", "Dive"],
        "Marksman": ["Hypercarry", "Scaling", "Poke"],
        "Support": ["Utility", "Peel", "CC"],
    }
    tags: list[str] = []
    for t in dd_tags:
        for mapped in mapping.get(t, []):
            if mapped not in tags:
                tags.append(mapped)
    return tags[:3] if tags else ["Skirmisher", "Teamfight"]


def _infer_damage_type(dd_tags: list[str], info: dict[str, Any]) -> str:
    attack = int(info.get("attack", 5))
    magic = int(info.get("magic", 5))
    if "Marksman" in dd_tags and magic < 6:
        return "AD"
    if "Mage" in dd_tags and attack < 5:
        return "AP"
    if abs(attack - magic) <= 2 and attack >= 5 and magic >= 5:
        return "Mixed"
    return "AP" if magic > attack else "AD"


def _deterministic_win_rate(champ_id: str) -> float:
    digest = hashlib.sha256(champ_id.encode("utf-8")).digest()
    # Map deterministically into [0.482, 0.524]
    ratio = int.from_bytes(digest[:2], "big") / 65535.0
    return round(0.482 + ratio * 0.042, 3)


def fetch_champions(timeout: float = 20.0) -> tuple[str, list[dict[str, Any]]]:
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        ver_resp = client.get(VERSIONS_URL)
        ver_resp.raise_for_status()
        versions = ver_resp.json()
        latest_version = versions[0]

        champ_resp = client.get(CHAMPION_URL_TMPL.format(ver=latest_version))
        champ_resp.raise_for_status()
        raw_data = champ_resp.json()["data"]

    champions: list[dict[str, Any]] = []
    for champ_id in sorted(raw_data.keys()):
        entry = raw_data[champ_id]
        dd_tags = entry.get("tags", [])
        info = entry.get("info", {})
        override = PRO_OVERRIDES.get(champ_id, {})

        record = {
            "id": champ_id,
            "name": entry.get("name", champ_id),
            "roles": override.get("roles") or _infer_roles(dd_tags, info),
            "tags": override.get("tags") or _infer_tactical_tags(dd_tags),
            "damage_type": override.get("damage_type") or _infer_damage_type(dd_tags, info),
            "icon_url": ICON_URL_TMPL.format(ver=latest_version, champ_id=champ_id),
            "base_win_rate": float(override.get("base_win_rate") or _deterministic_win_rate(champ_id)),
        }
        champions.append(record)

    return latest_version, champions


def main() -> None:
    version, champions = fetch_champions()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(champions, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[fetch_ddragon] Saved {len(champions)} champions (patch {version}) -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
