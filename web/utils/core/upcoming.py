from datetime import date, datetime, timedelta
import requests

from web.cache import get_cache_entry
from web.config import CORE_CONFIG, get_league_config


def fetch_upcoming(sport, league=None, days=3):
    league_key, league_cfg = get_league_config(sport, league)
    espn_sport = CORE_CONFIG[sport]["espn_sport"]
    espn_league = league_cfg["espn_league"]

    entry = get_cache_entry(sport, league_key, "upcoming")
    now = int(datetime.now().timestamp())
    deltatime = abs(int(entry["timestamp"]) - now)

    if entry["data"] and deltatime < 300:
        print("from cache")
        return entry["data"]

    print("fetching it")
    today = date.today()
    events = []
    seen_ids = set()

    for offset in range(days):
        day_str = (today + timedelta(days=offset)).strftime("%Y%m%d")
        url = f"https://site.api.espn.com/apis/site/v2/sports/{espn_sport}/{espn_league}/scoreboard?dates={day_str}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        day_data = response.json()
        for event in day_data.get("events", []):
            event_id = event.get("id")
            if event_id is None or event_id not in seen_ids:
                if event_id is not None:
                    seen_ids.add(event_id)
                events.append(event)

    data = {"events": events}
    entry["data"] = data
    entry["timestamp"] = now
    return data
