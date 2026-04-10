import requests
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

_last_fetch_error = None


def get_last_fetch_error():
    return _last_fetch_error


def _normalize_codeforces_contest(contest):
    start_ts = contest.get("startTimeSeconds")
    if start_ts is None:
        return None

    start_iso = datetime.fromtimestamp(start_ts, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    contest_id = contest.get("id")
    contest_url = f"https://codeforces.com/contests/{contest_id}" if contest_id else "https://codeforces.com/contests"

    return {
        "name": contest.get("name", "Codeforces Contest"),
        "site": "CodeForces",
        "url": contest_url,
        "start_time": start_iso,
    }


def _fetch_from_codeforces():
    response = requests.get("https://codeforces.com/api/contest.list?gym=false", timeout=10)
    response.raise_for_status()
    payload = response.json()

    if payload.get("status") != "OK":
        raise RuntimeError("Codeforces API returned non-OK status")

    contests = []
    for contest in payload.get("result", []):
        # Keep upcoming and currently active contests.
        if contest.get("phase") not in {"BEFORE", "CODING"}:
            continue
        normalized = _normalize_codeforces_contest(contest)
        if normalized:
            contests.append(normalized)

    return contests

def fetch_contests():
    global _last_fetch_error
    url = os.getenv("KONTESTS_URL")
    if not url:
        _last_fetch_error = "KONTESTS_URL is not set"
        print(f"Error fetching data: {_last_fetch_error}")
        return []
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        _last_fetch_error = None
        return response.json()
    except Exception as e:
        primary_error = str(e)
        print(f"Error fetching data from KONTESTS_URL: {primary_error}")

    try:
        contests = _fetch_from_codeforces()
        _last_fetch_error = None
        return contests
    except Exception as e:
        fallback_error = str(e)
        _last_fetch_error = f"kontests: {primary_error} | codeforces: {fallback_error}"
        print(f"Error fetching fallback data: {_last_fetch_error}")
        return []