"""Client for the Orders API (see API.md)."""
import json
import urllib.request


def fetch_orders(base_url, token):
    req = urllib.request.Request(base_url + "/v1/orders", headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["data"]
