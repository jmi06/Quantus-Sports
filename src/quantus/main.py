from datetime import datetime
import os
import argparse
from pathlib import Path
import time

import configuration as config
import fetch
import store
import calculations
import graphics

# Set working directory to project root
project_root = Path(__file__).resolve().parent.parent.parent
os.chdir(project_root)

parser = argparse.ArgumentParser()

parser.add_argument(
    "--sport",
    required=True,
    choices=list(config.list_sports()),
    help="Sports league to update",
)

parser.add_argument(
    "--once",
    action="store_true",
    help="Run a single cycle and exit instead of polling.",
)

parser.add_argument(
    "--admin",
    action="store_true",
    help="Ignore active hours.",
)

parser.add_argument(
    "--local-only",
    action="store_true",
    help="Save data to disk only (skip social posts and KV/database upload).",
)

args = parser.parse_args()

config.SPORT_NAME = args.sport
SPORT_NAME = config.SPORT_NAME

sport_config = config.load_sport_config(args.sport)
team_config = config.load_team_config(args.sport)

teams = {}
games = {}
order = {}


def run_cycle():

    games = fetch.load_games(SPORT_NAME)
    order = fetch.load_order(SPORT_NAME)
    teams = fetch.fetch_teams_espn(sport_config, team_config)

    # Add new games
    games = fetch.fetch_new_games_espn(SPORT_NAME, games, sport_config, teams)

    # Re-calculate ratings
    calculations.calculate_elo(games, teams, sport_config["k_mult"], sport_config["c_value"])

    # Organize data
    order = calculations.build_rankings(sport_config, teams, games)

    store.save_teams(teams, SPORT_NAME)
    store.save_games(games, SPORT_NAME)
    store.save_order(order, SPORT_NAME)

    if not args.local_only:
        # Create new social posts
        for game_id, game in games.items():
            if game.get("socialpost") == False:
                graphics.create_game_post(SPORT_NAME, game_id, games, order)

        store.upload_rankings_to_kv(order, games)


def check_time():
    current = datetime.now()
    return current.hour >= 13 or current.hour < 4

def sleep(duration, intervals):
    step = duration / intervals

    for i in range(intervals):
        time.sleep(step)
        print(f"{int((i+1)*step)}/{duration}")

def main():

    if args.once:
        run_cycle()
        return

    while check_time() or args.admin:
        run_cycle()
        sleep(duration=900, intervals=30)
    return

if __name__ == "__main__":
    main()