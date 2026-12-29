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

from quantus import configuration as config

REQUEST_TIMEOUT = 15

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
DEFAULT_TEXT_COLOR = "#EEEEEE"


parser = argparse.ArgumentParser()

parser.add_argument(
    "--sport",
    required=True,
    choices=list(config.list_sports()),
    help="Sport key to post rankings for.",
)

args = parser.parse_args()


def load_team_colours(sport_key):
    with open("config/colours.json", "r") as f:
        return json.load(f).get(sport_key, {})


def get_team_color(team_name, team_colours):
    colour_name = team_colours.get(team_name)
    return COLOR_PALETTE.get(colour_name, DEFAULT_TEXT_COLOR)


def get_human_date():
    dt = datetime.datetime.now()
    day = dt.day

    if 11 <= day <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")

    return dt.strftime(f"%B {day}{suffix}")


def build_graphic(sport_key, sport_config, order_data, team_colours):
    today = get_human_date()
    league = sport_config["league"]
    sport_color = sport_config["color"]
    teams = list(order_data["all"].keys())[:10]

    rows = "\n".join(
        f'        <h3 class="game-row">'
        f'<span style="color:{get_team_color(team, team_colours)}">#{rank}: {team}</span>'
        f"{order_data['all'][team]['elo']}</h3>"
        for rank, team in enumerate(teams, start=1)
    )

    html_content = f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Ubuntu:wght@400;500;700&display=swap');
        html{{background-color: #232931; height: 100%;}}
        *{{font-family: "Ubuntu", sans-serif;}}

        h3{{text-align:left;}}
        .predictions{{
            width: 85%;
            height: 70%;
            text-align: center;
            flex-direction: column;
            margin: auto;
            justify-content: space-evenly;
        }}
        .game-row{{
            align-items: center;
            margin: 30px auto 10px auto;
            line-height: 1;
            white-space: nowrap;
            color: white;
            font-size: min(6vh, 3.5vw);
            display: flex;
            justify-content: space-between;
            width: 80%;
        }}
        </style>

        <h1 style="text-align:center; font-size: 5vh; margin-top: 15px; margin-bottom: 5px; color:{sport_color}">{league.upper()} Rankings</h1>
        <h3 style="text-align:center; font-size: 3vh; color:white; margin: 5px;">As of {today}</h3>
        <div class="predictions">
{rows}
        </div>
        <h4 style="text-align:center; width: 100%; left: 50%; transform: translateX(-50%); position:fixed; bottom:0; font-weight: 400; font-size: 3vh; color:white; margin: 5px;">QuantusSports.vercel.app/{sport_key}</h4>
    """

    post_dir = Path(f"data/{sport_key}/post")
    post_dir.mkdir(parents=True, exist_ok=True)
    html_path = post_dir / f"{sport_key}_rankings.html"
    png_path = post_dir / f"{sport_key}_rankings.png"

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
        "--window-size=800,900",
        "--hide-scrollbars",
        file_url,
    ]
    subprocess.run(command, check=True)
    return png_path


def create_post(sport_key, sport_config, image_path):
    """Upload the rankings graphic and post it to Bluesky."""
    load_dotenv(f"env/{sport_key}.env")

    bluesky_handle = os.getenv("BLUESKY_USERNAME")
    bluesky_password = os.getenv("BLUESKY_PASSWORD")

    sport = sport_config["sport"]
    league = sport_config["league"]
    now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")

    resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        json={"identifier": bluesky_handle, "password": bluesky_password},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    session = resp.json()

    print(bluesky_handle)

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

    url_text = f"QuantusSports.vercel.app/{sport_key}/ratings"
    post_text = f"{league.upper()} Rankings powered by Quantus{sport.capitalize()}\n\n{url_text}"

    facets = [
        {
            "index": {
                "byteStart": post_text.find(url_text),
                "byteEnd": post_text.find(url_text) + len(url_text),
            },
            "features": [
                {
                    "$type": "app.bsky.richtext.facet#link",
                    "uri": f"https://{url_text}",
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
                    "aspectRatio": {"width": 800, "height": 900},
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
    raise RuntimeError(f"Failed to post rankings to Bluesky for {sport_key} after 3 attempts")


def main():
    config.SPORT_NAME = args.sport

    sport_config = config.load_sport_config(args.sport)
    team_colours = load_team_colours(args.sport)

    with open(f"data/{args.sport}/order.json", "r") as f:
        order_data = json.load(f)

    image_path = build_graphic(args.sport, sport_config, order_data, team_colours)
    create_post(args.sport, sport_config, image_path)


if __name__ == "__main__":
    main()
