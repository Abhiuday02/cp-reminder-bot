import os
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler

try:
    from .handlers import start_command, contests_command
    from .reminders import configure_scheduler, shutdown_scheduler
except ImportError:
    from handlers import start_command, contests_command
    from reminders import configure_scheduler, shutdown_scheduler

load_dotenv()

if __name__ == '__main__':
    TOKEN = os.getenv("TELEGRAM_TOKEN")
    if not TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN is not set")
    async def _post_init(application):
        configure_scheduler(application)

    async def _post_shutdown(application):
        shutdown_scheduler(application)

    app = ApplicationBuilder().token(TOKEN).post_init(_post_init).post_shutdown(_post_shutdown).build()

    # Registering commands
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("contests", contests_command))

    print("🚀 CP Bot is live...")
    app.run_polling()