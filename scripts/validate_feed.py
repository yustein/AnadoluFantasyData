#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "v1"


def load(name: str) -> dict:
    return json.loads((FEED / name).read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    manifest = load("manifest.json")
    assert manifest["schemaVersion"] == 1
    assert manifest["seasonId"] == "2026-2027"
    files = {item["kind"]: item for item in manifest["files"]}
    required = {"TEAMS", "PLAYERS", "FIXTURES", "PLAYER_STATS", "NEWS"}
    missing = required - set(files)
    assert not missing, f"missing manifest files: {sorted(missing)}"

    for item in manifest["files"]:
        path = FEED / item["path"]
        assert path.exists(), f"missing file: {item['path']}"
        actual = sha256(path)
        assert actual == item["sha256"], f"hash mismatch for {item['path']}: {actual}"

    teams = load(files["TEAMS"]["path"])
    players = load(files["PLAYERS"]["path"])
    fixtures = load(files["FIXTURES"]["path"])
    stats = load(files["PLAYER_STATS"]["path"])
    news = load(files["NEWS"]["path"])

    club_ids = {team["clubId"] for team in teams["teams"]}
    player_ids = {player["playerId"] for player in players["players"]}
    fixture_ids = {fixture["fixtureId"] for fixture in fixtures["fixtures"]}

    assert len(club_ids) == len(teams["teams"]), "duplicate club id"
    assert len(player_ids) == len(players["players"]), "duplicate player id"
    assert len(news["items"]) == len({item["newsId"] for item in news["items"]}), "duplicate news id"

    for player in players["players"]:
        assert player["clubId"] in club_ids, f"unknown player club: {player['playerId']}"
        assert player["position"] in {"GK", "DEF", "MID", "FWD"}, f"bad position: {player['playerId']}"
        assert 30 <= int(player["fantasyPriceTenths"]) <= 120, f"bad price: {player['playerId']}"

    for fixture in fixtures["fixtures"]:
        assert fixture["homeClubId"] in club_ids, f"unknown home club: {fixture['fixtureId']}"
        assert fixture["awayClubId"] in club_ids, f"unknown away club: {fixture['fixtureId']}"

    for row in stats["stats"]:
        assert row["fixtureId"] in fixture_ids, f"unknown stat fixture: {row['fixtureId']}"
        assert row["playerId"] in player_ids, f"unknown stat player: {row['playerId']}"
        assert row["clubId"] in club_ids, f"unknown stat club: {row['clubId']}"

    for item in news["items"]:
        assert item["category"] in {"RESULT", "TRANSFER", "LEAGUE", "DATA", "GENERAL"}
        assert item["sourceUrl"].startswith("https://"), f"non-https source: {item['newsId']}"
        for club_id in item.get("clubIds", []):
            assert club_id in club_ids, f"unknown news club: {club_id}"

    print(
        f"OK: {len(teams['teams'])} clubs, {len(players['players'])} players, "
        f"{len(fixtures['fixtures'])} fixtures, {len(news['items'])} news items"
    )


if __name__ == "__main__":
    main()
