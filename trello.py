"""Create Trello cards and attach script files."""
import requests

import config

API = "https://api.trello.com/1"


def _headers() -> dict:
    # Key/token go in a header (not the URL) so they never appear in error messages.
    return {
        "Authorization": f'OAuth oauth_consumer_key="{config.TRELLO_API_KEY}", '
        f'oauth_token="{config.TRELLO_TOKEN}"'
    }


def _check(resp: requests.Response, what: str) -> None:
    if not resp.ok:
        hint = ""
        if resp.status_code == 401:
            hint = " (the Trello account in config.json has no access to this list/board)"
        raise RuntimeError(f"Trello {what} failed: {resp.status_code} {resp.text[:100]}{hint}")


def create_card(list_id: str, name: str, desc: str, label_ids: list[str]) -> dict:
    data = {"idList": list_id, "name": name, "desc": desc, "pos": "top"}
    if label_ids:
        data["idLabels"] = ",".join(label_ids)
    resp = requests.post(f"{API}/cards", headers=_headers(), data=data, timeout=60)
    _check(resp, "create card")
    return resp.json()


def attach_text(card_id: str, filename: str, text: str) -> None:
    resp = requests.post(
        f"{API}/cards/{card_id}/attachments",
        headers=_headers(),
        files={"file": (filename, text.encode("utf-8"), "text/plain")},
        timeout=60,
    )
    _check(resp, "attach file")
