from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

def parse_contest_start(date_str):
    if not date_str:
        return None

    return datetime.fromisoformat(date_str.replace("Z", "+00:00"))

def format_to_ist(date_str):
    utc_dt = parse_contest_start(date_str)
    if utc_dt is None:
        return "Unknown time"

    ist_dt = utc_dt.astimezone(IST)
    
    return ist_dt.strftime('%d %b, %I:%M %p')

def to_ist_datetime(date_str):
    utc_dt = parse_contest_start(date_str)
    if utc_dt is None:
        return None

    return utc_dt.astimezone(IST)