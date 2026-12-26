# Starts the database and backend in Docker, then the website. Press Ctrl+C to stop the website.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot

if (-not (Test-Path (Join-Path $root '.env'))) { throw 'Run .\scripts\setup.ps1 first.' }

docker compose --project-directory $root up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw 'Docker could not start VIDYORA. Is Docker Desktop open?' }

if (Get-NetTCPConnection -State Listen -LocalPort 3100 -ErrorAction SilentlyContinue) {
    Write-Host 'The website is already running: http://localhost:3100'
    exit 0
}
Write-Host 'Website: http://localhost:3100    Backend guide: http://localhost:8100/docs    Test mailbox: http://localhost:8025'
npm --prefix (Join-Path $root 'apps/web') run dev
