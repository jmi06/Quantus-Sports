import argparse
import sys
import time
import os
from datetime import date, timedelta
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent.parent
os.chdir(project_root)

sys.path.insert(0, str(project_root / "src"))
sys.path.insert(0, str(project_root / "src" / "quantus"))

from quantus import fetch
from quantus import store
from quantus import configuration as config

parser = argparse.ArgumentParser(
    description="Backfill all regular-season games for a sport from season start."
)
parser.add_argument(
    "--sport",
    required=True,
    choices=list(config.list_sports()),
    help="Sport key to backfill.",
)
parser.add_argument(
    "--start",
    help="Start date in YYYY-MM-DD format (defaults to sport season_start).",
)
parser.add_argument(
    "--end",
    help="End date in YYYY-MM-DD format (defaults to today).",
)
parser.add_argument(
    "--delay",
    type=float,
    default=1.0,
    help="Seconds to pause between ESPN API requests (default: 1.0).",
)
parser.add_argument(
    "--local-only",
    action="store_true",
    help="Save data to disk only (skip social posts and KV/database upload).",
)

args = parser.parse_args()

sport_config = config.load_sport_config(args.sport)
team_config = config.load_team_config(args.sport)


def iter_dates(start_date, end_date):
    delta = timedelta(days=1)
    current_date = start_date
    dates = []

    while current_date <= end_date:
        dates.append(current_date.strftime('%Y%m%d'))
        current_date += delta

    return dates


def backfill_games(sport_key, start_date, end_date, delay=1.0):

    teams = fetch.fetch_teams_espn(sport_config, team_config)
    games = {}

    dates = list(iter_dates(start_date, end_date))
    for i, day in enumerate(dates):
        print(day)
        fetch.fetch_new_games_espn(
            args.sport,
            games,
            sport_config,
            teams,
            date=day,
            skip_post=True,
        )

        time.sleep(delay)

    store.save_games(games, args.sport)
    print(f"Saved {len(games)} games")


def main():
    start_str = args.start or sport_config.get("season_start")
    start_date = date.fromisoformat(start_str)

    if args.end:
        end_date = date.fromisoformat(args.end)
    else:
        end_date = date.today()
        
    backfill_games(args.sport, start_date, end_date, delay=args.delay)


if __name__ == "__main__":
    main()
