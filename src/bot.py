import os
import logging
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

from telegram import Update

try:
    from .handlers import start_command, contests_command
    from .db import get_client
    from .reminders import configure_scheduler, shutdown_scheduler
except ImportError:
    from handlers import start_command, contests_command
    from db import get_client
    from reminders import configure_scheduler, shutdown_scheduler

load_dotenv()
logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def _error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("Unhandled exception while processing an update", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message is not None:
        await update.effective_message.reply_text(
            "⚠️ Temporary server issue while handling your request. Please try again in a minute."
        )

if __name__ == '__main__':
    TOKEN = os.getenv("TELEGRAM_TOKEN")
    if not TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN is not set")
    async def _post_init(application):
        # Validate Mongo connectivity at boot so deployment errors fail fast.
        get_client()
        configure_scheduler(application)

    async def _post_shutdown(application):
        shutdown_scheduler(application)

    app = ApplicationBuilder().token(TOKEN).post_init(_post_init).post_shutdown(_post_shutdown).build()

    # Registering commands
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("contests", contests_command))
    app.add_error_handler(_error_handler)

    print("🚀 CP Bot is live...")
    app.run_polling()