#!/bin/sh
set -e
# Run DB migrations then API + Telegram bot (single container for small hosts).
# For API-only, use the default Dockerfile CMD (uvicorn only) instead.
PORT="${PORT:-8001}"
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port "$PORT" &
python -m app.bot.main_bot &
wait
