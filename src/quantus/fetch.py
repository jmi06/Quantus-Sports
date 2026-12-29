import json
import requests

REQUEST_TIMEOUT = 15
def load_games(sport):
    with open(f"data/{sport}/games.json") as f:
        return json.load(f)

def load_order(sport):
    with open(f"data/{sport}/order.json") as f:
        return json.load(f)

def fetch_teams_espn(sport_config, team_config):
    url = f"https://site.api.espn.com/apis/site/v2/sports/{sport_config['sport']}/{sport_config['league']}/teams"

    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        raw_teams = data["sports"][0]["leagues"][0]["teams"]
    except Exception as e:
        print(f"Error while fetching teams: {e}")
        return

    teams = {}

    for team in raw_teams:
        name = team["team"]["displayName"]
        meta = team_config.get(name)
        if meta is None:
            print(f"Warning: unknown team '{name}' not found in team_config.json")
            meta = {}
        teams[name] = {
            'elo':1000,
            'games':[],
            'division': meta.get("division"),
            'sub-division': meta.get('sub-division'),
            'record': "",
        }

    return teams

def grab_team_data(competitor):
    team_info = competitor["team"]
    records = competitor.get("records") or []
    record = records[0]["summary"] if records else ""
    return {
        "team_name": team_info["displayName"],
        "winner": competitor["winner"],
        "score": competitor["score"],
        "logo": team_info.get("logo", ""),
        "abbreviation": team_info["abbreviation"],
        "record": record,
    }

def fetch_new_games_espn(sport, games, sport_config, teams, date=None, skip_post=False) -> dict:
    url = f"https://site.api.espn.com/apis/site/v2/sports/{sport_config['sport']}/{sport_config['league']}/scoreboard"

    if date:
        url += f"?dates={date}"
    
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        events = data["events"]
    except Exception as e:
        print(f"Error while fetching games: {e}")
        return games
    for game in events:
        game_id = game["uid"]
        competitors = game["competitions"][0]["competitors"]
        team1 = competitors[0]
        team2 = competitors[1]

        team1_name = team1["team"]["displayName"]
        team2_name = team2["team"]["displayName"]
        if team1_name not in teams or team2_name not in teams:
            print(f"Skipping game {game_id}: unknown team ({team1_name} vs {team2_name})")
            continue

        for team in [team1, team2]:
            name = team["team"]["displayName"]
            records = team.get("records") or []

            if name in teams and records:
                teams[name]["record"] = records[0]["summary"]

        is_regular_season = (game.get("season") or {}).get("slug") == "regular-season"
        is_final = game.get("status", {}).get("type", {}).get("name") == "STATUS_FINAL"
        notes = game["competitions"][0].get("notes") or []
        is_cup_final = any(
            "nba cup championship" in (n.get("headline") or "").lower()
            for n in notes
        )

        if is_regular_season and is_final and not is_cup_final and game_id not in games:
            games[game_id] = {
                "socialpost": skip_post,
                "points_diff": abs(float(team1["score"]) - float(team2["score"])),
                "date": game["date"].split("T")[0],
                "timestamp": game["date"],
                "team_1": grab_team_data(team1),
                "team_2": grab_team_data(team2),
            }

    return games