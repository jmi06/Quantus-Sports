# Endpoints, values, and configuration information grouped by sport -> league.
CORE_CONFIG = {
    "basketball": {
        "default_league": "nba",
        "espn_sport": "basketball",
        "css": "basketball",
        "leagues": {
            "nba": {
                "display_name": "NBA",
                "internal_id": "NBAbasketball",
                "worker_url": "https://dark-mountain-23d8.jmi06.workers.dev/",
                "espn_league": "nba",
                "k_mult": 32,
                "c_value": 400,
                "division_titles": ["All", "Eastern", "Western"],
                "divisions": ["all", "Eastern", "Western"],
                "seasons": ["2026-2027","2025-2026"]
            },
        },
    },
    "hockey": {
        "default_league": "nhl",
        "espn_sport": "hockey",
        "css": "hockey",
        "leagues": {
            "nhl": {
                "display_name": "NHL",
                "internal_id": "NHLhockey",
                "worker_url": "https://shy-recipe-1436.jmi06.workers.dev/",
                "espn_league": "nhl",
                "k_mult": 128,
                "c_value": 400,
                "division_titles": ["All", "Eastern", "Western", "Eastern Atlantic", "Eastern Metropolitan", "Western Pacific", "Western Central"],
                "divisions": ["all", "Eastern", "Western", "Eastern Atlantic", "Eastern Metropolitan", "Western Pacific", "Western Central"],
                "seasons": ["2026-2027","2025-2026"]

            },
        },
    },
    "baseball": {
        "default_league": "mlb",
        "espn_sport": "baseball",
        "css": "baseball",
        "leagues": {
            "mlb": {
                "display_name": "MLB",
                "internal_id": "MLBbaseball",
                "worker_url": "https://falling-frog-ec91.jmi06.workers.dev/",
                "espn_league": "mlb",
                "k_mult": 64,
                "c_value": 400,
                "division_titles": ["All", "AL", "NL", "AL East", "AL Central", "AL West", "NL East", "NL Central", "NL West"],
                "divisions": ["all", "AL", "NL", "AL East", "AL Central", "AL West", "NL East", "NL Central", "NL West"],
                "seasons": ["2026", "2025"]

            },
        },
    },
}


def get_league_config(sport, league=None):
    """Return (league_key, league_config) for a sport, defaulting to the first league in config."""
    sport_cfg = CORE_CONFIG[sport]
    first_league = next(iter(sport_cfg["leagues"]))
    league_key = (league or first_league).lower()
    if league_key not in sport_cfg["leagues"]:
        raise KeyError(f"Unknown league '{league_key}' for sport '{sport}'")
    return league_key, sport_cfg["leagues"][league_key]


def get_season(league_cfg, season=None):
    """Return a validated season string for a league, defaulting to the first season in config."""
    seasons = league_cfg.get("seasons", [])
    if not seasons:
        return None
    season_key = season or seasons[0]
    if season_key not in seasons:
        raise KeyError(f"Unknown season '{season_key}'")
    return season_key
