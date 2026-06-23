#!/bin/sh
set -e

PORT="${PORT:-8001}"

# Migrations run in CI (see cloudflare-containers.yml), not on every container cold start.
# Single worker; bind immediately so Cloudflare Containers can verify port 8001.
exec uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --workers 1 --timeout-keep-alive 30
