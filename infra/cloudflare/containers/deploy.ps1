param(
    [string]$Tag = "latest",
    [string]$ViteApiBaseUrl = "",
    [string]$ViteTelegramBotUrl = ""
)

$ErrorActionPreference = "Stop"

# Builds Docker images and pushes them to Cloudflare Containers registry.
# Requires: Docker Desktop and Wrangler auth.

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
Set-Location $RootDir

docker build -f infra/docker/Dockerfile.backend -t "sleep-tracker-backend:$Tag" .
wrangler containers push "sleep-tracker-backend:$Tag"

docker build -f infra/docker/Dockerfile.bot -t "sleep-tracker-bot:$Tag" .
wrangler containers push "sleep-tracker-bot:$Tag"

$frontendArgs = @("-f", "infra/docker/Dockerfile.frontend")
if ($ViteApiBaseUrl) {
    $frontendArgs += @("--build-arg", "VITE_API_BASE_URL=$ViteApiBaseUrl")
}
if ($ViteTelegramBotUrl) {
    $frontendArgs += @("--build-arg", "VITE_TELEGRAM_BOT_URL=$ViteTelegramBotUrl")
}
$frontendArgs += @("-t", "sleep-tracker-frontend:$Tag", ".")
docker build @frontendArgs
wrangler containers push "sleep-tracker-frontend:$Tag"

Write-Host "Images pushed with tag $Tag."
Write-Host "Now deploy/update container services using your Cloudflare dashboard/API with infra/cloudflare/containers/services.yaml."
