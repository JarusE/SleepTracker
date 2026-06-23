#!/usr/bin/env bash
# Apply Alembic migrations using DATABASE_URL from repo-root .env (same as PowerShell script).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ ! -f .env ]]; then
  echo "Missing .env — copy from .env.example and set DATABASE_URL for Supabase." >&2
  exit 1
fi
python -m pip install -q -r requirements.txt
python -m alembic upgrade head
echo "Migrations finished."
