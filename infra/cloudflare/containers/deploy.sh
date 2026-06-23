#!/usr/bin/env bash
set -euo pipefail


ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
TAG="${1:-latest}"

cd "$ROOT_DIR"

docker build -f infra/docker/Dockerfile.backend -t "sleep-tracker-backend:${TAG}" .
wrangler containers push "sleep-tracker-backend:${TAG}"

docker build -f infra/docker/Dockerfile.bot -t "sleep-tracker-bot:${TAG}" .
wrangler containers push "sleep-tracker-bot:${TAG}"

FE_ARGS=()
if [[ -n "${VITE_API_BASE_URL:-}" ]]; then
  FE_ARGS+=(--build-arg "VITE_API_BASE_URL=${VITE_API_BASE_URL}")
fi
if [[ -n "${VITE_TELEGRAM_BOT_URL:-}" ]]; then
  FE_ARGS+=(--build-arg "VITE_TELEGRAM_BOT_URL=${VITE_TELEGRAM_BOT_URL}")
fi

docker build -f infra/docker/Dockerfile.frontend "${FE_ARGS[@]}" -t "sleep-tracker-frontend:${TAG}" .
wrangler containers push "sleep-tracker-frontend:${TAG}"

echo "Images pushed with tag ${TAG}."
echo "Now deploy/update container services using your Cloudflare dashboard/API with infra/cloudflare/containers/services.yaml."
