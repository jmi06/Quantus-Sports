from datetime import datetime
import requests

from web.config import get_league_config, get_season
from web.cache import get_cache_entry


def fetch_ratings(sport, league=None, season=None):
    league_key, league_cfg = get_league_config(sport, league)
    seasons = league_cfg.get("seasons", [])
    season_key = get_season(league_cfg, season)
    is_current = not seasons or season_key == seasons[0]

    cache_key = f"rankings:{season_key}" if season_key else "rankings"
    entry = get_cache_entry(sport, league_key, cache_key)
    now = int(datetime.now().timestamp())
    deltatime = abs(int(entry["timestamp"]) - now)

    # Cache past seasons indefinitely; refresh current season every 5 minutes.
    if entry["data"] and (not is_current or deltatime < 300):
        print("from cache")
        return entry["data"]

    if is_current:
        url = league_cfg["worker_url"]
    else:
        archive_tpl = league_cfg.get("archive_url_template")
        if not archive_tpl:
            raise ValueError(
                f"No archive_url_template configured for {league_key} season {season_key}"
            )
        url = archive_tpl.format(season=season_key)

    print("fetching it")
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    entry["data"] = data
    entry["timestamp"] = now
    return data


def get_top_5(sport_data):
    teams = []
    for key, value in sport_data["all"].items():
        teams.append((key, value["elo"]))
    return teams[:5]