# Containers Gateway

Cloudflare Worker that routes traffic to Sleep Tracker backend and bot containers in production. Proxies API requests to the FastAPI service and serves the React frontend, enabling same-origin `/api` calls without a separate API subdomain.

See [infra/cloudflare/containers/README.md](../../infra/cloudflare/containers/README.md) for deployment instructions.

```bash
npm install
npm run dev    # local worker dev server
npm run deploy # deploy to Cloudflare
```
