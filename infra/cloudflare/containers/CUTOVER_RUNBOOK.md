# Cloudflare Containers cutover and rollback runbook

This runbook executes migration in safe stages for low initial traffic.

## Preconditions

- Backend, bot, and frontend images are pushed with one immutable tag.
- Supabase migrations are applied (`alembic upgrade head`).
- Secrets are present in Cloudflare for backend and bot.
- Redis container is private-only.

## Stage 0: Preflight

1. Verify backend health endpoint from container network.
2. Verify backend can read/write Redis cache keys.
3. Verify backend DB connectivity to Supabase.
4. Verify frontend build points to new API host.
5. Verify bot can start in polling mode and read `BOT_TOKEN`.

## Stage 1: Backend + Redis

1. Deploy `redis` container in private network.
2. Deploy `backend` with `REDIS_URL=redis://redis:6379/0`.
3. Run checks:
   - `GET https://api.yourdomain.com/health`
   - `GET https://api.yourdomain.com/metrics` (if token configured)
4. Observe for 15 minutes:
   - 5xx rate
   - p95 latency
   - restart count

## Stage 2: Frontend

1. Deploy frontend container with same release tag.
2. Switch frontend DNS to Cloudflare container route.
3. Run checks:
   - App shell loads
   - Login and one API read/write flow
   - Browser console has no CORS errors

## Stage 3: Bot

1. Deploy bot container with same release tag.
2. Confirm polling starts and bot responds in Telegram.
3. Observe for 15 minutes:
   - Bot restart count
   - API call failure rate from bot logs

## Rollback triggers

Rollback immediately if one of these occurs for 5+ minutes:

- API 5xx error rate > 2%
- p95 latency doubled from baseline
- Bot stops consuming updates
- DB connectivity errors continue after one restart

## Rollback procedure

1. Repoint frontend DNS/route to previous stable deployment.
2. Repoint API DNS/route to previous stable backend.
3. Redeploy `backend`, `bot`, and `frontend` with previous image tag.
4. Keep Redis as disposable cache; flush only if corrupted behavior appears.
5. Announce rollback and capture incident notes.

## Post-rollout verification

- 24h error budget within target.
- No sustained Redis fallback-to-memory warnings.
- Supabase connection pool remains stable.
- Bot polling stable with no repeated disconnect loops.
