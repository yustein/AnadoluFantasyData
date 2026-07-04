# Anadolu Fantasy Data

Public JSON feed for Anadolu Fantasy Manager.

This repo is the app's no-backend data distribution point. The Android app reads
`v1/manifest.json` from raw GitHub, verifies the SHA-256 hashes listed in the
manifest, and imports the referenced JSON files into its local Room database.

## Feed Files

- `v1/manifest.json` - feed version, source notes, and file hashes.
- `v1/teams.json` - current Süper Lig club field.
- `v1/players.json` - current fantasy player pool.
- `v1/fixtures.json` - fixtures and results when published.
- `v1/player_stats_round_0.json` - player stats; round files can be advanced as the season starts.
- `v1/news.json` - short source-backed feed items for league, result, transfer, and data updates.

## Update Model

The app has no central server. Updates happen by committing new JSON here:

1. Refresh the relevant source data.
2. Update the JSON files.
3. Run `python3 scripts/validate_feed.py`.
4. Commit and push to `main`.

The app will pick up the new snapshot on launch or when the user taps Sync.

## Source Policy

Store factual data, short original summaries, timestamps, and source links. Do
not store crests, player photos, kit artwork, copied articles, betting odds, or
private/API keys.
