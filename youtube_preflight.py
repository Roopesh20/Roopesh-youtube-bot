"""Read-only YouTube authorization and slot preflight. Never log credentials."""
import ast
import json
import os
import sys
from datetime import datetime, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ERRORS = {"invalid_grant", "invalid_client", "unauthorized_client", "invalid_scope", "access_denied"}

def request_json(request, label):
    try:
        with urlopen(request, timeout=25) as response:
            return json.load(response)
    except HTTPError as exc:
        if label == "OAuth refresh":
            try:
                code = json.loads(exc.read()).get("error")
            except Exception:
                code = None
            raise SystemExit("OAuth refresh failed: " + (code if code in ERRORS else "unknown")) from None
        raise SystemExit(f"{label} failed: HTTP {exc.code}") from None
    except (URLError, TimeoutError, ValueError):
        raise SystemExit(label + " failed: network or response error") from None

def main():
    try:
        credentials = json.loads(os.environ["YOUTUBE_TOKEN_JSON"])
        fields = {key: credentials[key] for key in ("client_id", "client_secret", "refresh_token")}
        if not all(isinstance(v, str) and v.strip() for v in fields.values()):
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        raise SystemExit("OAuth credential JSON invalid or incomplete") from None
    fields["grant_type"] = "refresh_token"
    result = request_json(Request("https://oauth2.googleapis.com/token", data=urlencode(fields).encode()), "OAuth refresh")
    token = result.get("access_token")
    if not isinstance(token, str) or not token:
        raise SystemExit("OAuth refresh failed: missing access token")
    print("OAuth refresh successful", flush=True)
    scopes = set(result.get("scope", "").split())
    if scopes and not {"https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"}.issubset(scopes):
        raise SystemExit("OAuth scopes missing required upload or readonly permission")

    def youtube(resource, **params):
        return request_json(Request("https://www.googleapis.com/youtube/v3/" + resource + "?" + urlencode(params), headers={"Authorization": "Bearer " + token}), "YouTube inventory")

    tree = ast.parse(Path("bot.py").read_text())
    expected = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CHANNEL" for t in n.targets))
    channels = youtube("channels", part="id,contentDetails", mine="true").get("items", [])
    if [c["id"] for c in channels] != [expected]:
        raise SystemExit("Wrong channel or missing channel permission")
    print("Target channel verified", flush=True)
    if len(sys.argv) == 1:
        print("Authorization-only check passed; no upload attempted", flush=True)
        return
    day, slot = sys.argv[1:]
    slots = {"12": time(12), "18": time(18), "22:30": time(22, 30)}
    target = datetime.combine(datetime.fromisoformat(day).date(), slots[slot], ZoneInfo("Asia/Kolkata"))
    entry = json.loads(Path("editorial", day + ".json").read_text())[list(slots).index(slot)]
    playlist = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = []
    page = None
    while True:
        params = dict(part="contentDetails", playlistId=playlist, maxResults=50)
        if page:
            params["pageToken"] = page
        response = youtube("playlistItems", **params)
        ids.extend(i["contentDetails"]["videoId"] for i in response.get("items", []))
        page = response.get("nextPageToken")
        if not page:
            break
    matching = []
    for offset in range(0, len(ids), 50):
        items = youtube("videos", part="snippet,status", id=",".join(ids[offset:offset+50])).get("items", [])
        for item in items:
            status = item.get("status", {})
            stamp = status.get("publishAt")
            scheduled = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None
            title = item.get("snippet", {}).get("title")
            if scheduled == target:
                if title != entry["title"]:
                    raise SystemExit("Intended publishing slot already occupied")
                matching.append(item)
            elif title == entry["title"]:
                raise SystemExit("Duplicate title in inventory; intended slot not verified")
    if len(matching) > 1:
        raise SystemExit("Multiple matching bookings; reconcile manually")
    if matching:
        item = matching[0]
        print("Existing upload ID:", item["id"], "actual status:", item["status"].get("privacyStatus"), "publishAt:", item["status"].get("publishAt"), flush=True)
    else:
        print("No matching title or occupied slot in authenticated inventory", flush=True)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        out.write("render=" + ("false" if matching else "true") + "\n")

if __name__ == "__main__":
    main()
