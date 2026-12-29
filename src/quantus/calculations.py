def win_probability(rating_a, rating_b, c_value):
    return 1 / (1 + 10 ** ((rating_b - rating_a) / c_value))


def format_delta(delta):
    if delta > 0:
        return f"+{delta}"
    return delta


def sort_teams_by_elo(teams):
    return dict(sorted(teams.items(), key=lambda item: item[1]["elo"], reverse=True))


def calculate_elo(games, teams, k_mult, c_value):
    sorted_games = sorted(
        games.items(),
        key=lambda item: (
            item[1].get("date", ""),
            item[1].get("timestamp", ""),
            item[0],
        ),
    )
    for game_id, game in sorted_games:
        team1 = game["team_1"]
        team2 = game["team_2"]

        team1["elo_before"] = teams[team1["team_name"]]["elo"]
        team2["elo_before"] = teams[team2["team_name"]]["elo"]

        elo_1 = float(team1["elo_before"])
        elo_2 = float(team2["elo_before"])

        win_prob_1 = win_probability(elo_1, elo_2, c_value)
        win_prob_2 = win_probability(elo_2, elo_1, c_value)

        k_factor = k_mult * (game["points_diff"] ** 0.5)
        result_1 = 1 if team1["winner"] else 0
        result_2 = 0 if team1["winner"] else 1

        new_elo_1 = round(elo_1 + k_factor * (result_1 - win_prob_1), 2)
        new_elo_2 = round(elo_2 + k_factor * (result_2 - win_prob_2), 2)

        team1["elo_after"] = new_elo_1
        team2["elo_after"] = new_elo_2

        team1["delta_elo"] = format_delta(round(new_elo_1 - elo_1, 2))
        team2["delta_elo"] = format_delta(round(new_elo_2 - elo_2, 2))

        teams[team1["team_name"]]["elo"] = new_elo_1
        teams[team2["team_name"]]["elo"] = new_elo_2
        teams[team1["team_name"]]["games"].append(game_id)
        teams[team2["team_name"]]["games"].append(game_id)


def update_team_records(teams, games):
    for team_name, team_data in teams.items():
        if not team_data["games"]:
            continue
        last_game_id = team_data["games"][-1]
        game = games.get(last_game_id)
        if not game:
            continue
        if game["team_1"]["team_name"] == team_name:
            team_data["record"] = game["team_1"]["record"]
        elif game["team_2"]["team_name"] == team_name:
            team_data["record"] = game["team_2"]["record"]


def calculate_prediction_accuracy(games, c_value):
    correct = 0
    wrong = 0
    tie = 0

    for game in games.values():
        elo_1 = float(game["team_1"]["elo_before"])
        elo_2 = float(game["team_2"]["elo_before"])

        prob_1 = win_probability(elo_1, elo_2, c_value)
        prob_2 = win_probability(elo_2, elo_1, c_value)

        if prob_1 == prob_2:
            tie += 1
        elif (prob_1 > prob_2 and game["team_1"]["winner"]) or (prob_1 < prob_2 and game["team_2"]["winner"]):
            correct += 1
        else:
            wrong += 1

    return {"acc": f"{correct}-{wrong}-{tie}"}


def build_rankings(sport_config, teams, games):
    update_team_records(teams, games)

    order = {"all": sort_teams_by_elo(teams)}
    for group_name, filters in sport_config["groups"]:
        subset = {
            name: data
            for name, data in teams.items()
            if all(data.get(key) == val for key, val in filters.items())
        }
        order[group_name] = sort_teams_by_elo(subset)

    order["predictionAccuracy"] = calculate_prediction_accuracy(games, sport_config["c_value"])
    return order
