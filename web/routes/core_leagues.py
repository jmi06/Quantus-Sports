import math
import pytz
from datetime import datetime
from flask import Flask, render_template, request, jsonify, Blueprint, abort

from web.config import CORE_CONFIG, get_league_config, get_season
from web.utils.core.ratings import fetch_ratings
from web.utils.core.powerrankings import powerrankings
from web.utils.core.upcoming import fetch_upcoming

# Define the blueprint for core sports.
core_sport_blueprint = Blueprint('core_sports', __name__)


def resolve_league(sport_key):
    requested = request.args.get("league")
    try:
        return get_league_config(sport_key, requested)
    except KeyError:
        abort(404, description="League not found")


def resolve_season(league_cfg):
    requested = request.args.get("season")
    try:
        return get_season(league_cfg, requested)
    except KeyError:
        abort(404, description="Season not found")


# Core sports are only those that are in CORE_CONFIG.
@core_sport_blueprint.url_value_preprocessor
def validate_core_sport(url, values):
    if values and 'sport_key' in values:
        if values['sport_key'] not in CORE_CONFIG:
            abort(404, description="Sport not found")


@core_sport_blueprint.get("/<sport_key>/ratings")
def league_ratings(sport_key):
    sport_cfg = CORE_CONFIG[sport_key]
    league_key, league_cfg = resolve_league(sport_key)
    season_key = resolve_season(league_cfg)
    return render_template(
        "core/ratings_elo.html",
        sport_name=sport_cfg["espn_sport"].capitalize(),
        sport_key=sport_key,
        css_file=sport_cfg["css"],
        league=league_key,
        league_name=league_cfg["display_name"],
        leagues=list(sport_cfg["leagues"].items()),
        season=season_key,
        seasons=league_cfg.get("seasons", []),
        divisions=league_cfg["divisions"],
        division_titles=league_cfg["division_titles"],
    )


@core_sport_blueprint.get("/<sport_key>/powerrankings")
def league_powerrankings(sport_key):
    sport_cfg = CORE_CONFIG[sport_key]
    league_key, league_cfg = resolve_league(sport_key)
    powerrankings7day = powerrankings(sport_key, 7, league_key)
    powerrankings14day = powerrankings(sport_key, 14, league_key)
    powerrankings30day = powerrankings(sport_key, 30, league_key)

    return render_template(
        "core/powerrankings.html",
        sport_key=sport_key,
        css_file=sport_cfg["css"],
        league=league_key,
        league_name=league_cfg["display_name"],
        leagues=list(sport_cfg["leagues"].items()),
        sevenday=powerrankings7day,
        fourteenday=powerrankings14day,
        thirtyday=powerrankings30day,
    )


@core_sport_blueprint.get("/<sport_key>/predictions")
def league_predictions(sport_key):
    sport_cfg = CORE_CONFIG[sport_key]
    league_key, league_cfg = resolve_league(sport_key)
    c_value = float(league_cfg.get("c_value", 400))

    upcoming_games = fetch_upcoming(sport_key, league_key)
    current_rankings = fetch_ratings(sport_key, league_key)
    pred_data = []  # Holds match data

    # Assemble the predictions.
    for game in upcoming_games['events']:
        match_date = game['date']

        utc_time = datetime.fromisoformat(match_date.replace('Z', '+00:00'))
        user_timezone = request.args.get('timezone', 'UTC')

        # Attempt to use the user's timezone, if we can't, use Eastern time.
        try:
            user_tz = pytz.timezone(user_timezone)
            local_time = utc_time.astimezone(user_tz)
            time_of_day = local_time.strftime("%B %-d %Y %-I:%M%p")
        except Exception:
            local_time = utc_time.astimezone(pytz.timezone("America/Boston"))
            time_of_day = local_time.strftime("%B %-d %Y %-I:%M%p")

        # Data for the home and away teams that we will need later on
        home_team_fullname = game["competitions"][0]["competitors"][0]["team"]["displayName"]
        away_team_fullname = game["competitions"][0]["competitors"][1]["team"]["displayName"]
        if home_team_fullname not in current_rankings['all'] or away_team_fullname not in current_rankings['all']:
            continue

        home_team_name = game["competitions"][0]["competitors"][0]["team"]["shortDisplayName"]
        home_team_rating = current_rankings['all'][home_team_fullname]['elo']
        home_team_placement = list(current_rankings['all'].keys()).index(home_team_fullname)

        away_team_name = game["competitions"][0]["competitors"][1]["team"]["shortDisplayName"]
        away_team_rating = current_rankings['all'][away_team_fullname]['elo']
        away_team_placement = list(current_rankings['all'].keys()).index(away_team_fullname)

        # Away and home win probabilities (according to Elo formula)
        home_team_winprob = f"{round(100.0 / (1 + math.pow(10, (away_team_rating - home_team_rating) / c_value)))}%"
        away_team_winprob = f"{round(100.0 / (1 + math.pow(10, (home_team_rating - away_team_rating) / c_value)))}%"

        # Add to our list of matches
        match_data = [time_of_day, home_team_name, home_team_rating, home_team_placement, home_team_winprob, away_team_name, away_team_rating, away_team_placement, away_team_winprob]
        pred_data.append(match_data)

    # Parse and calculate accuracy
    accuracy = current_rankings['predictionAccuracy']['acc'].split('-')
    total_games = int(accuracy[0]) + int(accuracy[1])
    accuracy_record = round(int(accuracy[0]) / total_games, 3) if total_games > 0 else 0.0

    return render_template(
        "core/predictions.html",
        match_data=pred_data,
        sport_key=sport_key,
        css_file=sport_cfg["css"],
        league=league_key,
        league_name=league_cfg["display_name"],
        leagues=list(sport_cfg["leagues"].items()),
        accuracy=current_rankings['predictionAccuracy'],
        accuracy_record=accuracy_record,
    )


# Displays graph and summary of team's performance
@core_sport_blueprint.get("/<sport_key>/team")
def display_team_data(sport_key):
    sport_cfg = CORE_CONFIG[sport_key]
    league_key, league_cfg = resolve_league(sport_key)
    season_key = resolve_season(league_cfg)

    team = request.args.get("team")  # Team in the address arguments
    data = fetch_ratings(sport_key, league_key, season_key)
    if not team or team not in data['all']:
        abort(404, description="Team not found")
    game_ids = data['all'][team]['games']  # A list of the team's game IDs
    games = data['games']
    team_record = data['all'][team]['record']

    table_data = []
    ratings = []
    dates = []

    for id in game_ids:
        current_game = games[id]
        date = current_game["date"]
        title_prefix = ""
        opponent = ""
        score = ""
        result = ""

        if current_game['team_1']['team_name'] == team:
            # the game is at home
            title_prefix = "vs. "
            opponent = title_prefix + current_game['team_2']['team_name']
            score = f"{current_game['team_1']['score']}-{current_game['team_2']['score']}"

            if current_game['team_1']['winner'] == True:
                result = 'W'
            else:
                result = 'L'

            elo = current_game['team_1']["elo_after"]
            delta_elo = current_game['team_1']['delta_elo']

        else:
            title_prefix = "@ "
            opponent = title_prefix + current_game['team_1']['team_name']
            score = f"{current_game['team_2']['score']}-{current_game['team_1']['score']}"

            if current_game['team_2']['winner'] == True:
                result = 'W'
            else:
                result = 'L'

            delta_elo = current_game['team_2']['delta_elo']
            elo = current_game['team_2']["elo_after"]

        table_data.append([date, opponent, score, result, delta_elo])
        dates.append(date)
        ratings.append(elo)

    table_data.reverse()
    dates.reverse()
    ratings.reverse()
    return render_template(
        "core/team_info.html",
        sport_key=sport_key,
        css_file=sport_cfg["css"],
        league=league_key,
        league_name=league_cfg["display_name"],
        leagues=list(sport_cfg["leagues"].items()),
        season=season_key,
        seasons=league_cfg.get("seasons", []),
        table_data=table_data,
        team_name=team,
        record=team_record,
        ratings=ratings,
        dates=dates,
    )


@core_sport_blueprint.get("/<sport_key>/divisions")
def filter_divisions(sport_key):
    league_key, league_cfg = resolve_league(sport_key)
    season_key = resolve_season(league_cfg)
    division = request.args.get("division")
    try:
        teams = fetch_ratings(sport_key, league_key, season_key)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404

    if not division or division not in teams:
        abort(400, description="Division not found")

    division_teams = teams[division]

    sorted_teams = sorted(
        division_teams.items(),
        key=lambda x: x[1]['elo'],
        reverse=True,
    )
    return jsonify(sorted_teams)


@core_sport_blueprint.get("/<sport_key>/powerrankingsdata")
def pr_data(sport_key):
    league_key, _ = resolve_league(sport_key)
    sevenday = powerrankings(sport_key, 7, league_key)
    fourteenday = powerrankings(sport_key, 14, league_key)
    thirtyday = powerrankings(sport_key, 30, league_key)

    teams = {
        "7day": sevenday,
        "14day": fourteenday,
        "30day": thirtyday,
    }

    return jsonify(teams)