# Cloudflare Containers deployment

This directory contains deployment descriptors and helper scripts to run
`frontend`, `backend`, `bot`, and `redis` as separate Cloudflare Containers.

## GitHub: one push to `main` / `master` updates production

After you configure repository **Secrets** (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, optional `PRODUCTION_DATABASE_URL` for Alembic in CI — same as [production-migrate.yml](../../.github/workflows/production-migrate.yml)) and **Variables** (достаточно **`FRONTEND_URL`**, напр. `https://example.com`; smoke проверяет API health и `GET /api/telegram/webhook`; опционально `VITE_API_BASE_URL`, `VITE_TELEGRAM_BOT_URL`), every push to `main` or `master` runs [`.github/workflows/cloudflare-containers.yml`](../../.github/workflows/cloudflare-containers.yml): it builds `frontend/dist`, pushes Docker images tagged with the commit SHA, runs `alembic upgrade head` when `PRODUCTION_DATABASE_URL` is set, patches `workers/containers-gateway/wrangler.jsonc` in the runner to use those tags, runs `wrangler deploy` for the gateway Worker, then smoke-checks your URLs (with retries; bot health must return `ok`). Worker secrets already stored in Cloudflare (for example `DATABASE_URL`, `JWT_SECRET`, `BOT_TOKEN`) are not removed by deploy.

`infra/cloudflare/containers/deploy.sh` only pushes images; production updates require the gateway Worker deploy (CI or manual `wrangler deploy` in `workers/containers-gateway`).

## Services

- `backend`: FastAPI API container (`infra/docker/Dockerfile.backend`)
- `bot` (image `sleep-tracker-bot`): **local Docker polling** via `Dockerfile.bot`. **Production Telegram bot** runs as a **webhook** on the **backend** API (`POST /telegram/webhook` → `https://example.com/api/telegram/webhook` after deploy). CI smoke checks that webhook route, not a separate polling container.
- `frontend`: static app via nginx (`infra/docker/Dockerfile.frontend`)
- `redis`: optional; not deployed in the gateway stack. Chart/AI caches fall back to in-memory per backend instance until you add Redis (e.g. Upstash) and set `REDIS_URL`.

The file [`services.yaml`](services.yaml) describes the logical stack; **what actually runs in production** is defined by the **containers gateway Worker** (`workers/containers-gateway`), not by `services.yaml` alone.

## Environment and secrets matrix

### backend

- Required secrets: `DATABASE_URL`, `JWT_SECRET`, `GCP_PROJECT`, `BOT_TOKEN`
- Recommended secrets: `SENTRY_DSN`, `METRICS_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`
- Plain vars: `APP_ENV=production`, `DEBUG=False`, `LOG_LEVEL=INFO`,
  `LOG_JSON=True`, `CORS_ORIGINS=https://your-frontend-domain`,
  `BACKEND_URL=https://api.yourdomain.com`, `REDIS_URL=redis://redis:6379/0`

### bot

- Required secrets: `BOT_TOKEN`, `DATABASE_URL`, `JWT_SECRET`, `GCP_PROJECT`
- Plain vars: `APP_ENV=production`, `DEBUG=False`, `BACKEND_URL=http://backend:8001`,
  `REDIS_URL=redis://redis:6379/0`, `LOG_LEVEL=INFO`

### frontend

- Optional build vars: omit `VITE_API_BASE_URL` (or set `/api`) for same-origin API under the app hostname; otherwise `VITE_API_BASE_URL=https://api.yourdomain.com`. Optional: `VITE_TELEGRAM_BOT_URL`.

### redis

- Private service only, no public routes.
- Optional secret: `REDIS_PASSWORD` if you decide to enable ACL/auth.

## Secret bootstrap

1. Copy `secrets.backend.template.json` and `secrets.bot.template.json`.
2. Fill values locally (do not commit).
3. Push with:

```bash
wrangler secret bulk infra/cloudflare/containers/secrets.backend.json
wrangler secret bulk infra/cloudflare/containers/secrets.bot.json
```

If using a dedicated secrets store, use `wrangler secrets-store` commands and
bind them in your runtime config.

## Rollout operations

- Staged cutover and rollback steps are documented in `CUTOVER_RUNBOOK.md`.
