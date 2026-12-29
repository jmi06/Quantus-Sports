import argparse
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parent.parent.parent.parent
os.chdir(project_root)

sys.path.insert(0, str(project_root / "src"))
sys.path.insert(0, str(project_root / "src" / "quantus"))

from quantus import calculations
from quantus import configuration as config

REQUEST_TIMEOUT = 15

MATCHUP_COLORS = {
    "NHLhockey": ("#a7c7e7", "#e7a7e5"),
    "MLBbaseball": ("#91ffa3", "#63b3ed"),
    "NBAbasketball": ("#e7b0a7", "#e7a7da"),
}
DEFAULT_MATCHUP_COLORS = ("#a7c7e7", "#e7a7e5")


parser = argparse.ArgumentParser(
    description="Generate and post today's game predictions to Bluesky."
)
parser.add_argument(
    "--sport",
    required=True,
    choices=list(config.list_sports()),
    help="Sport key to post predictions for.",
)
args = parser.parse_args()


def format_accuracy(order_data):
    acc_str = order_data.get("predictionAccuracy", {}).get("acc", "0-0-0")
    parts = acc_str.split("-")
    wins = int(parts[0]) if len(parts) > 0 else 0
    losses = int(parts[1]) if len(parts) > 1 else 0
    total = wins + losses
    return round((wins / total) * 100, 1) if total > 0 else 0.0


def get_upcoming_games(sport_config, order_data):
    """Fetch today's regular-season games from ESPN and compute win probabilities."""
    today = datetime.date.today().isoformat().replace("-", "")
    sport = sport_config["sport"]
    league = sport_config["league"]
    c_value = sport_config["c_value"]
    url = f"https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard"

    print(today)
    data = None
    for attempt in range(3):
        try:
            response = requests.get(
                url,
                params={"dates": today},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()
            break
        except Exception as e:
            print(f"ERROR fetching upcoming games (attempt {attempt + 1}/3):", e)
    if data is None:
        raise RuntimeError(f"Failed to fetch upcoming {league.upper()} games after 3 attempts")

    predictions = []
    all_teams = order_data.get("all", {})

    for event in data.get("events", []):
        if (event.get("season") or {}).get("slug") != "regular-season":
            continue

        competitors = event["competitions"][0]["competitors"]
        home_team = competitors[0]["team"]["displayName"]
        away_team = competitors[1]["team"]["displayName"]
        home_short = competitors[0]["team"]["shortDisplayName"]
        away_short = competitors[1]["team"]["shortDisplayName"]

        if home_team not in all_teams or away_team not in all_teams:
            print(f"Warning: skipping {home_team} vs {away_team} (missing from order.json)")
            continue

        home_rating = float(all_teams[home_team]["elo"])
        away_rating = float(all_teams[away_team]["elo"])

        home_prob = round(calculations.win_probability(home_rating, away_rating, c_value) * 100, 1)
        away_prob = round(calculations.win_probability(away_rating, home_rating, c_value) * 100, 1)

        if home_prob > away_prob:
            prob, favored, favored_side = home_prob, home_short, "home"
        elif away_prob > home_prob:
            prob, favored, favored_side = away_prob, away_short, "away"
        else:
            prob, favored, favored_side = 50.0, "Tie", "tie"

        predictions.append(
            {
                "home": home_short,
                "away": away_short,
                "prob": prob,
                "favored": favored,
                "favored_side": favored_side,
            }
        )

    return predictions


def build_graphic(sport_key, sport_config, order_data, predictions):
    """Build the predictions HTML and capture a screenshot with headless Chromium."""
    league = sport_config["league"]
    sport_color = sport_config["color"]
    home_color, away_color = MATCHUP_COLORS.get(sport_key, DEFAULT_MATCHUP_COLORS)
    accuracy = format_accuracy(order_data)

    rows = []
    for pred in predictions:
        if pred["favored_side"] == "home":
            winner_color = home_color
        elif pred["favored_side"] == "away":
            winner_color = away_color
        else:
            winner_color = "white"

        rows.append(
            f"        <h3 class='game-row' style='color: white;'>"
            f"<span style='color:{home_color}'>{pred['home']}</span> @ "
            f"<span style='color:{away_color}'>{pred['away']}</span> | "
            f"<span style='color:{winner_color}'>{pred['prob']}% {pred['favored']}</span>"
            f"</h3>"
        )
    rows_html = "\n".join(rows)

    html_content = f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Ubuntu:wght@400;500;700&display=swap');
        html, body {{background-color: #232931; height: 800px; margin: 0;}}
        * {{font-family: "Ubuntu", sans-serif;}}
        .predictions {{
            width: 800px;
            height: 750px;
            display: flex;
            flex-direction: column;
            margin: auto;
            justify-content: space-evenly;
        }}
        h3 {{text-align: center;}}
        .game-row {{
            align-items: center;
            justify-content: center;
            margin: 0;
            line-height: 1;
            white-space: nowrap;
            font-size: min(6vh, 3.5vw);
        }}
        </style>

        <h1 style="text-align:center; font-size: 5vh; margin-top: 15px; margin-bottom: 5px; color:{sport_color}">{league.upper()} Predictions</h1>
        <h3 style="text-align:center; font-size: 3vh; color:white; margin: 5px;">{datetime.date.today().isoformat()}</h3>
        <h4 style="text-align:center; font-size: 2vh; margin: 15px; font-weight: 400; color: white;">Accuracy: {accuracy}%</h4>
        <div class="predictions">
{rows_html}
        </div>
        <h4 style="text-align:center; width: 100%; left: 50%; transform: translateX(-50%); position:fixed; bottom:0; font-weight: 400; font-size: 3vh; color:white; margin: 5px;">QuantusSports.vercel.app/{sport_key}</h4>
    """

    post_dir = Path(f"data/{sport_key}/post")
    post_dir.mkdir(parents=True, exist_ok=True)
    html_path = post_dir / f"{sport_key}_predictions.html"
    png_path = post_dir / f"{sport_key}_predictions.png"

    html_path.write_text(html_content)
    file_url = f"file://{html_path.resolve()}"
    print(file_url)

    command = [
        "chromium",
        "--headless=new",
        f"--screenshot={png_path}",
        "--virtual-time-budget=5000",
        "--force-device-scale-factor=2",
        "--run-all-compositor-stages-before-draw",
        "--window-size=800,1080",
        "--hide-scrollbars",
        file_url,
    ]
    subprocess.run(command, check=True)
    return png_path


def create_post(sport_key, sport_config, image_path):
    """Upload the predictions graphic and post it to Bluesky."""
    load_dotenv(f"env/{sport_key}.env")

    bluesky_handle = os.getenv("BLUESKY_USERNAME")
    bluesky_password = os.getenv("BLUESKY_PASSWORD")

    league = sport_config["league"]
    now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")

    resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        json={"identifier": bluesky_handle, "password": bluesky_password},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    session = resp.json()

    img_bytes = Path(image_path).read_bytes()
    if len(img_bytes) > 1000000:
        raise ValueError(
            f"image file size too large. 1000000 bytes maximum, got: {len(img_bytes)}"
        )

    resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.repo.uploadBlob",
        headers={
            "Content-Type": "image/png",
            "Authorization": "Bearer " + session["accessJwt"],
        },
        data=img_bytes,
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    blob = resp.json()["blob"]

    url_text = "QuantusSports.vercel.app"
    post_text = f"{league.upper()} predictions for {datetime.date.today().isoformat()}\n\n{url_text}"

    facets = [
        {
            "index": {
                "byteStart": post_text.find(url_text),
                "byteEnd": post_text.find(url_text) + len(url_text),
            },
            "features": [
                {
                    "$type": "app.bsky.richtext.facet#link",
                    "uri": f"https://{url_text}/",
                }
            ],
        },
    ]

    post = {
        "$type": "app.bsky.feed.post",
        "text": post_text,
        "createdAt": now,
        "facets": facets,
        "embed": {
            "$type": "app.bsky.embed.images",
            "images": [
                {
                    "alt": "",
                    "image": blob,
                    "aspectRatio": {"width": 800, "height": 1080},
                }
            ],
        },
    }

    for attempt in range(3):
        try:
            resp = requests.post(
                "https://bsky.social/xrpc/com.atproto.repo.createRecord",
                headers={"Authorization": "Bearer " + session["accessJwt"]},
                json={
                    "repo": session["did"],
                    "collection": "app.bsky.feed.post",
                    "record": post,
                },
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            print("posted to bluesky")
            return
        except Exception as e:
            print(f"bluesky is beefing (attempt {attempt + 1}/3):", e)
    raise RuntimeError(f"Failed to post predictions to Bluesky for {sport_key} after 3 attempts")


def main():
    config.SPORT_NAME = args.sport

    sport_config = config.load_sport_config(args.sport)
    with open(f"data/{args.sport}/order.json", "r") as f:
        order_data = json.load(f)

    predictions = get_upcoming_games(sport_config, order_data)
    print(predictions)

    if not predictions:
        print(f"No regular-season {sport_config['league'].upper()} games scheduled today; skipping post.")
        return

    image_path = build_graphic(args.sport, sport_config, order_data, predictions)
    create_post(args.sport, sport_config, image_path)


if __name__ == "__main__":
    main()
