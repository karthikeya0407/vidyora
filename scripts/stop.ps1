# Stops VIDYORA's database and backend. Your data is kept. Other projects are not affected.
docker compose --project-directory (Split-Path $PSScriptRoot) stop
exit $LASTEXITCODE
