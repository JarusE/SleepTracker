# Hyperdrive Edge Worker (Supabase connectivity)

This Worker exposes `GET /health`, which runs `SELECT 1` against Postgres through [Hyperdrive](https://developers.cloudflare.com/hyperdrive/). It does **not** replace the full FastAPI application in the repo root; use it to validate DNS, Hyperdrive, and CORS before or alongside hosting the Python API elsewhere or porting routes.

## One-time setup

1. In Supabase: copy the Postgres URI (direct connection, port 5432).
2. Create a Hyperdrive config:

   ```bash
   cd workers/hyperdrive-api
   npx wrangler hyperdrive create sleep-tracker-db --connection-string="postgres://postgres:PASSWORD@db.YOUR_REF.supabase.co:5432/postgres"
   ```

3. Put the returned UUID into `wrangler.toml` as `[[hyperdrive]]` → `id` (replace `REPLACE_ME_HYPERDRIVE_UUID`).
4. Set `CORS_ORIGINS` in `wrangler.toml` `[vars]` or in the dashboard to match your Cloudflare Pages site (`https://yourdomain.com,https://www.yourdomain.com`).

## Deploy

```bash
npm ci
npm run deploy
```

Bind `api.yourdomain.com` under the Worker → **Settings** → **Domains & Routes** / **Custom domains**.

## Verify (DNS + DB + CORS)

1. `curl -sS https://api.yourdomain.com/health` — expect JSON with `"database":"connected"`.
2. From the browser devtools on your Pages origin, call the API; `OPTIONS` preflight should succeed when `Origin` is listed in `CORS_ORIGINS`.
3. For the full REST API, set `CORS_ORIGINS` on the FastAPI host (see `.env.example`) to the same Page origins as here.

## GitHub Actions

Workflow `.github/workflows/cloudflare-worker-hyperdrive.yml` deploys on changes under `workers/hyperdrive-api/`. Configure secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.
