"""Generate and publish post-game summary graphics to Bluesky."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

import socialpost
import configuration as config

COLOR_PALETTE = {
    "Red": "#FF6161",
    "Navy Blue": "#8ea2fd",
    "Orange": "#ffb28f",
    "Light Blue": "#8EC7FD",
    "Blue": "#8ea2fd",
    "Black": "#C9C9C9",
    "Purple": "#bd8fff",
    "Green": "#a7e7b1",
    "Yellow": "#FFF88F",
}

BG_COLOR = "#232931"
RED = "#cc4e4e"
GREEN = "#4ECCA3"
TEXT_COLOR = "#EEEEEE"


def _parse_numeric_score(value):
    """Convert score string to int or float for numeric comparison."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return float(value)


def build_post_info(game):
    """Build post.json payload with winning team, losing team, and high-low score."""
    team_1 = game["team_1"]
    team_2 = game["team_2"]

    if team_1["winner"]:
        winning_team = team_1["team_name"]
        losing_team = team_2["team_name"]
    else:
        winning_team = team_2["team_name"]
        losing_team = team_1["team_name"]

    score_1 = team_1["score"]
    score_2 = team_2["score"]
    if _parse_numeric_score(score_1) >= _parse_numeric_score(score_2):
        score_text = f"{score_1}-{score_2}"
    else:
        score_text = f"{score_2}-{score_1}"

    return {
        "winning_team": winning_team,
        "losing_team": losing_team,
        "score": score_text,
    }


def _team_color(team_name, team_colours):
    """Resolve display color for a team abbreviation with safe fallback."""
    color_name = team_colours.get(team_name)
    return COLOR_PALETTE.get(color_name, TEXT_COLOR)


def render_post_image(game, order, output_path):
    """Render the post-game summary graphic to output_path."""
    team_colours = {}
    
    with open("config/colours.json") as f:
        team_colours = json.load(f).get(config.SPORT_NAME)
        

    team_1 = game["team_1"]
    team_2 = game["team_2"]

    font_prop = font_manager.FontProperties(fname=str(f"assets/Ubuntu-Bold.ttf"))
    tourney_font = font_manager.FontProperties(
        fname=str("assets/Tourney-SemiBold.ttf")
    )

    ranked_teams = list(order["all"].keys())
    team_1_rank = ranked_teams.index(team_1["team_name"]) + 1
    team_2_rank = ranked_teams.index(team_2["team_name"]) + 1

    fig, ax = plt.subplots(figsize=(16, 12))
    try:
        fig.patch.set_facecolor(BG_COLOR)
        ax.set_xlim(0, 1600)
        ax.set_ylim(0, 1200)
        ax.axis("off")

        ax.text(
            800, 1000, f"{game['date']}",
            fontsize=30, color=TEXT_COLOR, ha="center", va="center", fontproperties=font_prop,
        )
        ax.text(
            800, 900, f"{team_1['team_name']} vs. {team_2['team_name']}",
            fontsize=40, color=TEXT_COLOR, ha="center", va="center", fontproperties=font_prop,
        )
        ax.text(
            800, 550, f"{team_1['score']} - {team_2['score']}",
            fontsize=60, color=TEXT_COLOR, ha="center", va="center", fontproperties=font_prop,
        )

        for x_pos, team, rank in ((300, team_1, team_1_rank), (1300, team_2, team_2_rank)):
            delta_color = RED if str(team["delta_elo"]).startswith("-") else GREEN
            ax.text(
                x_pos, 400, f"[#{rank}] {team['elo_after']} ({team['delta_elo']})",
                fontsize=30, color=delta_color, ha="center", va="center", fontproperties=font_prop,
            )
            ax.text(
                x_pos, 300, f"{team['record']}",
                fontsize=30, color=TEXT_COLOR, ha="center", va="center", fontproperties=font_prop,
            )
            ax.text(
                x_pos, 600, team["abbreviation"],
                fontsize=100, color=_team_color(team["team_name"], team_colours),
                ha="center", va="center", fontproperties=tourney_font,
            )

        ax.text(
            800, 0, "QuantusSports.vercel.app",
            fontsize=20, color=TEXT_COLOR, ha="center", va="center", fontproperties=font_prop,
        )

        fig.savefig(output_path, dpi=60, bbox_inches="tight")
    finally:
        plt.close(fig)


def create_game_post(sport, game_id, games, order):
    """Create post.json and post.png for a game, mark it posted, and post to Bluesky."""
    sport_dir = f"data/{sport}"
    game = games[game_id]

    print("social Posting", game_id)

    with open(f"data/{config.SPORT_NAME}/post/post.json", "w") as f:
        json.dump(build_post_info(game), f)

    render_post_image(game, order, f"data/{sport}/post/post.png")

    socialpost.create_post(sport)
    game["socialpost"] = True
    
    with open(f"data/{config.SPORT_NAME}/games.json", "w") as f:
        json.dump(games, f)

