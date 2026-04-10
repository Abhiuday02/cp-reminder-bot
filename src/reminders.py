import html
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

try:
    from .scraper import fetch_contests
    from .storage import get_chat_ids
    from .utils import format_to_ist, to_ist_datetime
except ImportError:
    from scraper import fetch_contests
    from storage import get_chat_ids
    from utils import format_to_ist, to_ist_datetime

IST = ZoneInfo("Asia/Kolkata")


def build_daily_message(contests):
    message = "🏆 <b>Contests for today</b>\n\n"
    for contest in contests:
        name = html.escape(str(contest.get("name", "Unknown contest")))
        site = html.escape(str(contest.get("site", "Unknown platform")))
        url = html.escape(str(contest.get("url", "")), quote=True)

        message += f"<b>{name}</b>\n"
        message += f"📍 {site}\n"
        message += f"⏰ {format_to_ist(contest.get('start_time'))}\n"
        message += f"🔗 <a href='{url}'>Link</a>\n\n"

    return message


async def send_daily_contest_reminder(application):
    chat_ids = get_chat_ids()
    if not chat_ids:
        return

    contests = fetch_contests()
    today = datetime.now(IST).date()

    todays_contests = []
    for contest in contests:
        contest_start = to_ist_datetime(contest.get("start_time"))
        if contest_start and contest_start.date() == today:
            todays_contests.append(contest)

    if not todays_contests:
        return

    message = build_daily_message(todays_contests)
    for chat_id in chat_ids:
        await application.bot.send_message(
            chat_id=chat_id,
            text=message,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )


def configure_scheduler(application):
    scheduler = AsyncIOScheduler(timezone=IST)
    scheduler.add_job(
        send_daily_contest_reminder,
        CronTrigger(hour=8, minute=0, timezone=IST),
        args=[application],
        id="daily-contest-reminder",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    application.bot_data["scheduler"] = scheduler


def shutdown_scheduler(application):
    scheduler = application.bot_data.get("scheduler")
    if scheduler:
        scheduler.shutdown(wait=False)
