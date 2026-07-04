#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "v1"
USER_AGENT = "Mozilla/5.0 AnadoluFantasyData/1"


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def position(title: str) -> str:
    value = title.lower()
    if "goalkeeper" in value:
        return "GK"
    if "defender" in value or "back" in value:
        return "DEF"
    if "midfield" in value or "midfielder" in value:
        return "MID"
    return "FWD"


def price_for(pos: str, club_index: int, player_index: int) -> int:
    tier_bonus = max(0, 9 - min(club_index, 9))
    base = {"GK": 42, "DEF": 47, "MID": 52, "FWD": 57}[pos]
    rotation = max(0, 4 - min(player_index // 5, 4))
    return base + tier_bonus + rotation


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> None:
    generated_at = now_utc()
    teams = read_json(FEED / "teams.json")["teams"]
    players: list[dict] = []
    for club_index, team in enumerate(teams):
        provider = team.get("providerClubId", "")
        if not provider.startswith("transfermarkt:"):
            continue
        provider_id = provider.split(":", 1)[1]
        club_id = team["clubId"]
        slug = team.get("transfermarktSlug") or {
            "galatasaray": "galatasaray-istanbul",
            "fenerbahce": "fenerbahce-istanbul",
            "besiktas": "besiktas-istanbul",
            "basaksehir": "istanbul-basaksehir-fk",
            "erzurumspor": "buyuksehir-belediye-erzurumspor",
            "genclerbirligi": "genclerbirligi-ankara",
            "gaziantep": "gaziantep-fk",
            "corumfk": "corum-fk",
            "amedspor": "amed-sk",
            "rizespor": "caykur-rizespor",
        }.get(club_id, club_id)
        url = f"https://www.transfermarkt.us/{slug}/kader/verein/{provider_id}/saison_id/2026/plus/1"
        text = fetch(url)
        chunks = re.split(r'(?=<tr class="(?:odd|even)(?: [^"]*)?">)', text)
        seen: set[str] = set()
        club_count = 0
        for chunk in chunks:
            if "rueckennummer" not in chunk or "/profil/spieler/" not in chunk:
                continue
            pos_match = re.search(r'rueckennummer[^>]*title="([^"]+)"', chunk)
            player_match = re.search(r'<a href="/[^"<>]+/profil/spieler/(\d+)">\s*([^<]+?)\s*</a>', chunk, re.S)
            shirt_match = re.search(r"<div class=rn_nummer>([^<]+)</div>", chunk)
            if not (pos_match and player_match):
                continue
            provider_player_id = player_match.group(1)
            if provider_player_id in seen:
                continue
            seen.add(provider_player_id)
            club_count += 1
            raw_shirt = html.unescape(shirt_match.group(1)).strip() if shirt_match else ""
            pos = position(html.unescape(pos_match.group(1)))
            players.append(
                {
                    "playerId": f"{club_id}-{provider_player_id}",
                    "providerPlayerId": f"transfermarkt:{provider_player_id}",
                    "displayName": html.unescape(player_match.group(2)).strip(),
                    "clubId": club_id,
                    "position": pos,
                    "shirtNumber": int(raw_shirt) if raw_shirt.isdigit() else None,
                    "fantasyPriceTenths": price_for(pos, club_index, club_count),
                    "isActive": True,
                    "status": "AVAILABLE",
                    "statusNote": "Roster snapshot; transfer changes arrive through the public feed.",
                    "lastUpdatedUtc": generated_at,
                }
            )
        time.sleep(0.25)

    if len(players) < 200:
        raise SystemExit(f"Refusing to publish too-small roster: {len(players)} players")

    players_file = read_json(FEED / "players.json")
    old_count = len(players_file.get("players", []))
    players_file["players"] = players
    players_file["source"]["generatedAtUtc"] = generated_at
    write_json(FEED / "players.json", players_file)
    print(f"Updated players.json: {old_count} -> {len(players)} players")


if __name__ == "__main__":
    main()
