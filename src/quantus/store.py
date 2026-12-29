import json
import os
import requests
from dotenv import load_dotenv
import configuration as config

REQUEST_TIMEOUT = 15

def save_teams(data, sport):
    with open(f"data/{sport}/teams.json", "w") as f:
        json.dump(data, f)

def save_order(data, sport):
    with open(f"data/{sport}/order.json", "w") as f:
        json.dump(data, f)

def save_games(data, sport):
    with open(f"data/{sport}/games.json", "w") as f:
        json.dump(data, f)


def upload_rankings_to_kv(order, games):
    load_dotenv(f"env/{config.SPORT_NAME}.env")

    api_token = os.getenv("RANKINGS_API_TOKEN")
    account_id = os.getenv("RANKINGS_ACCOUNT_ID")
    namespace_id = os.getenv("RANKINGS_NAMESPACE_ID")
    kv_key = os.getenv("RANKINGS_KV_KEY")

    if not all((api_token, account_id, namespace_id, kv_key)):
        print("Missing Cloudflare rankings environment variables; skipping upload.")
        return

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
        f"/storage/kv/namespaces/{namespace_id}/values/{kv_key}"
    )
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload = {**order, "games": games}

    try:
        response = requests.put(
            url,
            headers=headers,
            data=json.dumps(payload),
            timeout=REQUEST_TIMEOUT,
        )
        if response.status_code == 200:
            print("Rankings updated successfully")
        else:
            print(f"Failed to update rankings: {response.status_code} {response.text}")
        print("Games Added")
    except requests.RequestException as exc:
        print(f"Error uploading rankings to Cloudflare: {exc}")
