# Asks for your Claude API key, saves it in .env and restarts the backend.
# The key is hidden while you paste it, and it is saved only on this computer.
param([string]$EnvFile = (Join-Path (Split-Path $PSScriptRoot) ".env"), [switch]$NoRestart)
$ErrorActionPreference = "Stop"

if (-not (Test-Path $EnvFile)) { Write-Host "There is no .env file yet. Run scripts\start.ps1 first."; exit 1 }
$hidden = Read-Host "Paste your key, then press Enter. It stays hidden" -AsSecureString
$key = [Net.NetworkCredential]::new("", $hidden).Password.Trim()
if ($key -notmatch '^sk-ant-[A-Za-z0-9_-]{20,}$') {
    Write-Host "That does not look like a Claude API key. It should start with sk-ant-. Nothing was changed."
    exit 1
}

$lines = @([IO.File]::ReadAllLines($EnvFile) | Where-Object { $_ -notmatch '^\s*AI_API_KEY\s*=' })
[IO.File]::WriteAllLines($EnvFile, [string[]]($lines + "AI_API_KEY=$key"))
Write-Host "Key saved."
if ($NoRestart) { exit 0 }

docker compose --project-directory (Split-Path $PSScriptRoot) up -d --wait
if ($LASTEXITCODE -ne 0) { Write-Host "The key is saved, but the backend did not start. Is Docker running?"; exit 1 }
Write-Host "Done. The real AI is connected."
