import requests
import os
import re
import html
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

_last_fetch_error = None
HEADERS = {"User-Agent": "Mozilla/5.0"}


def get_last_fetch_error():
    return _last_fetch_error


def _to_iso_utc(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_mixed_datetime(value):
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)

    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None

        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            pass

        for fmt in (
            "%Y-%m-%d %H:%M:%S%z",
            "%Y-%m-%d %H:%M:%S",
            "%d %b %Y %H:%M:%S",
            "%d %b %Y  %H:%M:%S",
        ):
            try:
                dt = datetime.strptime(raw, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue

    return None


def _normalize_codeforces_contest(contest):
    start_ts = contest.get("startTimeSeconds")
    if start_ts is None:
        return None

    start_iso = _to_iso_utc(datetime.fromtimestamp(start_ts, tz=timezone.utc))
    contest_id = contest.get("id")
    contest_url = f"https://codeforces.com/contests/{contest_id}" if contest_id else "https://codeforces.com/contests"

    return {
        "name": contest.get("name", "Codeforces Contest"),
        "site": "CodeForces",
        "url": contest_url,
        "start_time": start_iso,
    }


def _fetch_from_codeforces():
    response = requests.get("https://codeforces.com/api/contest.list?gym=false", timeout=10, headers=HEADERS)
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


def _normalize_codechef_contest(contest):
    start_dt = _parse_mixed_datetime(contest.get("contest_start_date_iso") or contest.get("contest_start_date"))
    if start_dt is None:
        return None

    contest_code = contest.get("contest_code")
    contest_url = f"https://www.codechef.com/{contest_code}" if contest_code else "https://www.codechef.com/contests"

    return {
        "name": contest.get("contest_name", "CodeChef Contest"),
        "site": "CodeChef",
        "url": contest_url,
        "start_time": _to_iso_utc(start_dt),
    }


def _fetch_from_codechef():
    response = requests.get("https://www.codechef.com/api/list/contests/all", timeout=10, headers=HEADERS)
    response.raise_for_status()
    payload = response.json()

    contests = []
    for section in ("present_contests", "future_contests"):
        for contest in payload.get(section, []):
            normalized = _normalize_codechef_contest(contest)
            if normalized:
                contests.append(normalized)

    return contests


def _fetch_from_atcoder():
    response = requests.get("https://atcoder.jp/contests/?lang=en", timeout=10, headers=HEADERS)
    response.raise_for_status()
    page = response.text

    table_match = re.search(r"<h3>Upcoming Contests</h3>.*?<tbody>(.*?)</tbody>", page, re.S)
    if not table_match:
        return []

    contests = []
    rows = re.findall(r"<tr>(.*?)</tr>", table_match.group(1), re.S)
    for row in rows:
        time_match = re.search(r"<time[^>]*>(.*?)</time>", row, re.S)
        time_text = html.unescape(time_match.group(1).strip()) if time_match else ""
        if "+" not in time_text:
            time_text = f"{time_text}+0900"

        start_dt = _parse_mixed_datetime(time_text)
        if start_dt is None:
            continue

        links = re.findall(r"<a href=\"(/contests/[^\"]+)\"[^>]*>(.*?)</a>", row, re.S)
        if not links:
            continue

        contest_path, contest_name_html = links[-1]
        contest_name = html.unescape(re.sub(r"<.*?>", "", contest_name_html)).strip()

        contests.append(
            {
                "name": contest_name or "AtCoder Contest",
                "site": "AtCoder",
                "url": f"https://atcoder.jp{contest_path}",
                "start_time": _to_iso_utc(start_dt),
            }
        )

    return contests


def _fetch_from_hackerrank():
    response = requests.get(
        "https://www.hackerrank.com/rest/contests/upcoming?limit=50&offset=0",
        timeout=10,
        headers=HEADERS,
    )
    response.raise_for_status()
    payload = response.json()

    now_ts = int(datetime.now(timezone.utc).timestamp())
    contests = []
    for contest in payload.get("models", []):
        start_ts = contest.get("epoch_starttime")
        if start_ts is not None and start_ts < now_ts:
            continue

        end_ts = contest.get("epoch_endtime")
        if end_ts is not None and end_ts < now_ts:
            continue

        start_dt = _parse_mixed_datetime(start_ts)
        if start_dt is None:
            continue

        slug = contest.get("slug")
        contest_url = f"https://www.hackerrank.com/contests/{slug}" if slug else "https://www.hackerrank.com/contests"

        contests.append(
            {
                "name": contest.get("name", "HackerRank Contest"),
                "site": "HackerRank",
                "url": contest_url,
                "start_time": _to_iso_utc(start_dt),
            }
        )

    return contests


def _fetch_from_leetcode():
    payload = {
        "query": "query upcomingContests { upcomingContests { title titleSlug startTime duration } }"
    }
    response = requests.post(
        "https://leetcode.com/graphql",
        json=payload,
        timeout=10,
        headers={"Content-Type": "application/json", **HEADERS},
    )
    response.raise_for_status()
    data = response.json()

    contests = []
    for contest in data.get("data", {}).get("upcomingContests", []):
        start_dt = _parse_mixed_datetime(contest.get("startTime"))
        if start_dt is None:
            continue

        slug = contest.get("titleSlug")
        contest_url = f"https://leetcode.com/contest/{slug}" if slug else "https://leetcode.com/contest/"

        contests.append(
            {
                "name": contest.get("title", "LeetCode Contest"),
                "site": "LeetCode",
                "url": contest_url,
                "start_time": _to_iso_utc(start_dt),
            }
        )

    return contests


def _fetch_from_gfg():
    # GFG does not provide a stable public contest API; this endpoint works intermittently.
    response = requests.get(
        "https://practiceapi.geeksforgeeks.org/api/vr/events/?page_number=1&page_size=50",
        timeout=10,
        headers=HEADERS,
    )
    response.raise_for_status()
    payload = response.json()

    event_list = payload.get("results") or payload.get("data") or payload.get("events") or []
    contests = []
    for event in event_list:
        start_dt = _parse_mixed_datetime(
            event.get("start_time")
            or event.get("start_date")
            or event.get("event_start_time")
            or event.get("event_start_date")
        )
        if start_dt is None:
            continue

        url = event.get("url") or event.get("registration_url") or "https://www.geeksforgeeks.org/events/"
        if isinstance(url, str) and url.startswith("/"):
            url = f"https://www.geeksforgeeks.org{url}"

        contests.append(
            {
                "name": event.get("name") or event.get("title") or "GeeksforGeeks Event",
                "site": "GeeksforGeeks",
                "url": url,
                "start_time": _to_iso_utc(start_dt),
            }
        )

    return contests


def _sort_and_dedupe(contests):
    seen = set()
    unique = []
    for contest in contests:
        key = (
            str(contest.get("name", "")).strip().lower(),
            str(contest.get("site", "")).strip().lower(),
            str(contest.get("start_time", "")).strip(),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(contest)

    def sort_key(item):
        dt = _parse_mixed_datetime(item.get("start_time"))
        if dt is None:
            return datetime.max.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    unique.sort(key=sort_key)
    return unique


def _fetch_from_fallback_sources():
    source_fetchers = [
        ("codeforces", _fetch_from_codeforces),
        ("codechef", _fetch_from_codechef),
        ("atcoder", _fetch_from_atcoder),
        ("hackerrank", _fetch_from_hackerrank),
        ("leetcode", _fetch_from_leetcode),
        ("gfg", _fetch_from_gfg),
    ]

    merged = []
    errors = []
    for source_name, fetcher in source_fetchers:
        try:
            merged.extend(fetcher())
        except Exception as exc:
            errors.append(f"{source_name}: {exc}")

    if merged:
        return _sort_and_dedupe(merged), errors

    raise RuntimeError(" | ".join(errors) if errors else "No fallback sources available")

def fetch_contests():
    global _last_fetch_error
    url = os.getenv("KONTESTS_URL")
    if not url:
        _last_fetch_error = "KONTESTS_URL is not set"
        print(f"Error fetching data: {_last_fetch_error}")
        return []
    try:
        response = requests.get(url, timeout=10, headers=HEADERS)
        response.raise_for_status()
        _last_fetch_error = None
        return _sort_and_dedupe(response.json())
    except Exception as e:
        primary_error = str(e)
        print(f"Error fetching data from KONTESTS_URL: {primary_error}")

    try:
        contests, fallback_errors = _fetch_from_fallback_sources()
        if fallback_errors:
            print(f"Partial fallback errors: {' | '.join(fallback_errors)}")
        _last_fetch_error = None
        return contests
    except Exception as e:
        fallback_error = str(e)
        _last_fetch_error = f"kontests: {primary_error} | fallbacks: {fallback_error}"
        print(f"Error fetching fallback data: {_last_fetch_error}")
        return []