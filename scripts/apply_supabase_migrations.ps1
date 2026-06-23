# Apply Alembic migrations to the database URL in .env (Supabase or local Postgres).
# Prerequisites: Python venv with requirements.txt installed; .env at repo root with
# DATABASE_URL (postgresql+psycopg2://...), GCP_PROJECT, JWT_SECRET (>=32 chars for DEBUG=False).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".env")) {
    Write-Error "Missing .env in repo root. Copy from .env.example and set DATABASE_URL for Supabase."
}

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) { Write-Error "Python not found on PATH." }

& $py.Source -m pip install -q -r requirements.txt
& $py.Source -m alembic upgrade head
Write-Host "Migrations finished."
