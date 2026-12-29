import requests
import json
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
import configuration as config_file

REQUEST_TIMEOUT = 15

def create_post(sport):

    config = {
        "NBAbasketball" :{
            "platform": "QuantusBasketball",
            "tag": "NBA"
        },
        "NHLhockey" :{
            "platform": "QuantusHockey",
            "tag": "NHL"

        },
        "MLBbaseball" :{
            "platform": "QuantusBaseball",
            "tag": "MLB"

        }
    }

    load_dotenv(f"env/{sport}.env")

    BLUESKY_HANDLE = os.getenv('BLUESKY_USERNAME')
    BLUESKY_PASSWORD = os.getenv('BLUESKY_PASSWORD')

    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    postNow = datetime.now()
    formatted_time = postNow.strftime("%I:%M %p")

    resp = requests.post(

        "https://bsky.social/xrpc/com.atproto.server.createSession",
        json={"identifier": BLUESKY_HANDLE, "password": BLUESKY_PASSWORD},
        timeout=REQUEST_TIMEOUT,

    )

    session = resp.json()

    with open(f"data/{config_file.SPORT_NAME}/post/post.png", "rb") as f:
        img_bytes = f.read()

    if len(img_bytes) > 1000000:
        raise Exception(
            f"image file size too large. 1000000 bytes maximum, got: {len(img_bytes)}"
        )

    resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.repo.uploadBlob",
        headers={
            "Content-Type": 'image/png',
            "Authorization": "Bearer " + session["accessJwt"],
        },
        data=img_bytes,
        timeout=REQUEST_TIMEOUT,
    )

    blob = resp.json()["blob"]

    post_info = {}

    with open(f"data/{config_file.SPORT_NAME}/post/post.json", 'r') as f:
        post_info = json.load(f)

    post_text = f"{config[sport]['platform']} Update as of {formatted_time}: \n{post_info['winning_team']} beat {post_info['losing_team']} {post_info['score']} \nSee more at https://QuantusSports.vercel.app/ \n{config[sport]['tag']}"

    facets = [
        {
            "index": {
                "byteStart": post_text.find("https://QuantusSports.vercel.app/"),
                "byteEnd": post_text.find("https://QuantusSports.vercel.app/") + len("https://QuantusSports.vercel.app/")
            },
            "features": [{"$type": "app.bsky.richtext.facet#link", "uri": "https://QuantusSports.vercel.app/"}]
        },
        {
            "index": {
                "byteStart": post_text.find(config[sport]['tag']),
                "byteEnd": post_text.find(config[sport]['tag']) + len(config[sport]['tag'])
            },
            "features": [{"$type": "app.bsky.richtext.facet#tag", "tag": config[sport]['tag']}]
        }
    ]

    post = {
        "$type": "app.bsky.feed.post",
        "text": post_text,
        "createdAt": now,
        'facets': facets
    }

    post["embed"] = {
        "$type": "app.bsky.embed.images",
        "images": [{
            "alt": "",
            "image": blob,
            "aspectRatio": {"width": 313, "height": 236}
        }],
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
    raise RuntimeError(f"Failed to post to Bluesky for {sport} after 3 attempts")