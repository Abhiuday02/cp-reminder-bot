# CP Reminder Bot

A Telegram bot that helps competitive programmers stay updated about upcoming coding contests.

## Purpose

`cp-reminder-bot` was built to solve a simple problem: missing contests because of busy schedules.

This bot automatically fetches contest data, formats it into a readable Telegram message, and sends reminders so you can join on time.

## What This Bot Does

- Registers your Telegram chat when you send `/start`
- Fetches upcoming contests using an API
- Sends contest details with:
  - contest name
  - platform/site name
  - start time (shown in IST)
  - direct contest link
- Supports on-demand contest fetch using `/contests`
- Sends a daily reminder at **8:00 AM IST** for contests happening that day
- Stores subscribed chat IDs in MongoDB for persistent reminders
- Uses multi-source fallback when the primary API is unreachable:
  - Codeforces
  - CodeChef
  - AtCoder
  - HackerRank
  - LeetCode
  - GeeksforGeeks (best effort, endpoint availability may vary)

## Commands

- `/start` - Enable reminders for your chat
- `/contests` - Get upcoming contests immediately

## Tech Stack

- Python
- python-telegram-bot
- APScheduler
- Requests
- MongoDB (PyMongo)
- python-dotenv

## Project Structure

- `src/bot.py` - Bot entrypoint and command registration
- `src/handlers.py` - Telegram command handlers
- `src/scraper.py` - Contest API fetching logic and fallback behavior
- `src/reminders.py` - Daily scheduler and reminder message flow
- `src/storage.py` - Chat ID persistence helpers
- `src/db.py` - MongoDB client/database setup
- `src/utils.py` - Time parsing/IST formatting helpers

## Setup

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd cp-reminder-bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Create/update `.env` in the project root:

```env
TELEGRAM_TOKEN=your_telegram_bot_token
KONTESTS_URL=https://kontests.net/api/v1/all
MONGODB_URI=your_mongodb_connection_string
MONGODB_DB=cp_reminder_bot
MONGODB_USE_CERTIFI=true
# Optional override when you need a custom CA file path
# MONGODB_TLS_CA_FILE=/etc/ssl/certs/ca-certificates.crt
```

### 3. Run the bot

```bash
python src/bot.py
```

## How Reminder Flow Works

1. User sends `/start`
2. Bot stores `chat_id` in MongoDB
3. Scheduler runs daily at 8:00 AM IST
4. Bot fetches contests and filters contests for today
5. Bot sends formatted reminders to all registered chat IDs

## Notes

- Keep the bot process running continuously for scheduled reminders.
- If the primary contest API is down, fallback data is aggregated from multiple platforms.
- Do not commit `.env` to GitHub.

## Deploy on Railway

This project is ready for Railway as a long-running worker process.

### 1. Push code to GitHub

Make sure your repository contains:

- `requirements.txt`
- `railway.json`
- source code under `src/`

### 2. Create Railway project

1. Go to Railway dashboard.
2. Click `New Project`.
3. Choose `Deploy from GitHub repo`.
4. Select your `cp-reminder-bot` repository.

### 3. Add environment variables in Railway

In your Railway service, open `Variables` and add:

- `TELEGRAM_TOKEN`
- `KONTESTS_URL`
- `MONGODB_URI`
- `MONGODB_DB`

You can copy names from `.env.example`.

### 4. Deploy and verify

Railway will auto-build and start using:

```bash
python src/bot.py
```

After deploy:

1. Open Railway `Deployments` logs and confirm `CP Bot is live...` appears.
2. Open Telegram and send `/start`.
3. Send `/contests` to verify contest fetch.

### 5. Important production note

Run only one Railway service instance for this bot token. Multiple instances can cause Telegram polling conflict (`terminated by other getUpdates request`).

## Future Improvements

- Add platform filters (Codeforces, CodeChef, LeetCode, etc.)
- Add `/stop` command to unsubscribe chat
- Add custom reminder times per user
- Add deployment guide (Render/Railway/VPS)
