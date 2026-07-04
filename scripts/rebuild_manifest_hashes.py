#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "v1"
ORDER = ["teams.json", "players.json", "fixtures.json", "player_stats_round_0.json", "news.json"]


def sha_text(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> None:
    manifest_path = FEED / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest["files"]
    for item in files:
        item["sha256"] = sha_text(FEED / item["path"])
    manifest["dataUpdatedAtUtc"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    manifest["contentHash"] = hashlib.sha256(
        "\n".join((FEED / name).read_text(encoding="utf-8") for name in ORDER).encode("utf-8")
    ).hexdigest()
    write_json(manifest_path, manifest)
    print(f"Updated {manifest_path}")


if __name__ == "__main__":
    main()
