from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from web.cache import get_cache_entry
from web.config import get_league_config
from web.utils.core.ratings import fetch_ratings


def powerrankings(sport, days_back, league=None):
    league_key, league_cfg = get_league_config(sport, league)
    K_mult = league_cfg["k_mult"]
    c_value = float(league_cfg.get("c_value", 400))

    entry = get_cache_entry(sport, league_key, f"{days_back}daypowerrankings")
    now_ts = int(datetime.now().timestamp())
    deltatime = abs(int(entry["timestamp"]) - now_ts)

    if deltatime < 300:
        print("from cache power")
        league_data = entry["data"]
    else:
        print("fetching it power")
        league_data = fetch_ratings(sport, league_key)
        entry["data"] = league_data
        entry["timestamp"] = now_ts
    
    team_ratings = {}
    relevant_games = []
    eastern = ZoneInfo("America/New_York")
    now = datetime.now(eastern)
    games = league_data['games']

    for key, value in league_data['all'].items():
        team_ratings[key] = {"rating": value['elo'], "name": key}

    for key, value in league_data['games'].items():
        game_timestamp = datetime.fromisoformat(value["date"]).astimezone(eastern)
        x_days_ago = now - timedelta(days=days_back)
        
        if x_days_ago <= game_timestamp <= now:
            relevant_games.append(key)


    for game in relevant_games:
        team1rating = team_ratings[games[game]["team_1"]["team_name"]]['rating']
        team2rating = team_ratings[games[game]["team_2"]["team_name"]]['rating']

        team1winprob = 1/(1+10**((float(team2rating)-float(team1rating))/c_value))
        team2winprob = 1/(1+10**((float(team1rating)-float(team2rating))/c_value))

        if games[game]["team_1"]['winner'] == False:
            team1W = 0
            team2W = 1
        else:
            team1W = 1
            team2W = 0
            
        K = K_mult * games[game]["points_diff"]
        
        team1newrating = team1rating + K * (team1W-team1winprob)
        team2newrating = team2rating + K * (team2W-team2winprob)

        team_ratings[games[game]["team_1"]["team_name"]]['rating'] = round(team1newrating,2)
        team_ratings[games[game]["team_2"]["team_name"]]['rating'] = round(team2newrating,2)


    sorted_teams = dict(sorted(
        team_ratings.items(), 
        key=lambda item: item[1]['rating'], 
        reverse=True
    ))
    print(list(sorted_teams.items()))
    return list(sorted_teams.items())
