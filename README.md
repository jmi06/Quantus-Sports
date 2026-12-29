# QuantusSports

Sports ratings, power rankings, and game predictions for the NBA, NHL, and MLB.

Ratings are a modified Elo formula that factors in point differential. Everyone starts at 1000. Power rankings run the same formula over 7, 14, and 30 day windows. Predictions use the standard Elo expected score formula.

## Layout

- `src/quantus/` - fetches games from ESPN, calculates ratings, posts updates to Bluesky, and pushes JSON to Cloudflare KV
- `src/scripts/` - backfill script (`update_games.py`), CSV exporter (`generate_csv.py`), and scheduled post scripts
- `config/` - per-sport and per-team settings
- `web/` - Flask app deployed on Vercel (reads from the Cloudflare Workers and ESPN)

## Running locally

Web app:

```bash
pip install -r web/requirements.txt
python web/run.py
```

Data updater (single cycle without posting or uploading to KV):

```bash
python src/quantus/main.py --sport NBAbasketball --once --local-only
```

Backfill games:

```bash
python src/scripts/update_games.py --sport NHLhockey --start 2026-09-29
```

Config keys for Bluesky and Cloudflare KV go in `env/<sport>.env` (ignored by git).
