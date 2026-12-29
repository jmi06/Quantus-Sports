import json

SPORT_NAME = None

def load_sport_config(sport):
    with open("config/sport_config.json", "r") as f:
        return json.load(f).get(sport)

def load_team_config(sport):
    with open("config/team_config.json", "r") as f:
        return json.load(f).get(sport)

def list_sports():
    return ["NBAbasketball", "NHLhockey", "MLBbaseball"]