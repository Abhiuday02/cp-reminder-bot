import html
import logging

from telegram import Update
from telegram.ext import ContextTypes
from pymongo.errors import PyMongoError

try:
    from .scraper import fetch_contests, get_last_fetch_error
    from .storage import register_chat
    from .utils import format_to_ist
except ImportError:
    from scraper import fetch_contests, get_last_fetch_error
    from storage import register_chat
    from utils import format_to_ist

logger = logging.getLogger(__name__)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat:
        try:
            register_chat(chat.id)
        except PyMongoError:
            logger.exception("Failed to register chat due to MongoDB error")
            await update.message.reply_text(
                "⚠️ I can't enable reminders right now because the database is unreachable. "
                "Please try again shortly."
            )
            return

    await update.message.reply_text(
        "👋 Hello Abhiuday! Reminders are enabled for this chat.\n"
        "I will send a morning digest every day at 8:00 AM IST.\n"
        "Use /contests to see the upcoming CP contests anytime."
    )

async def contests_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Fetching contests...")
    data = fetch_contests()
    
    if not data:
        last_error = get_last_fetch_error()
        if last_error:
            await update.message.reply_text(
                "❌ Contest API is currently unreachable from your network.\n"
                "Please try again after a few minutes."
            )
        else:
            await update.message.reply_text("❌ No contests found.")
        return

    message = "🏆 <b>Upcoming CP Contests (IST)</b>\n\n"
    for c in data[:10]:  # Show top 10
        name = html.escape(str(c.get("name", "Unknown contest")))
        site = html.escape(str(c.get("site", "Unknown platform")))
        url = html.escape(str(c.get("url", "")), quote=True)
        start_time = c.get("start_time")

        message += f"<b>{name}</b>\n"
        message += f"📍 {site}\n"
        message += f"⏰ {format_to_ist(start_time)}\n"
        message += f"🔗 <a href='{url}'>Link</a>\n\n"

    await update.message.reply_text(message, parse_mode='HTML', disable_web_page_preview=True)