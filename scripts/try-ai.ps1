# Asks the real AI 25 test questions and writes a report to read. Costs up to about 50 cents.
# Needs AI_API_KEY in .env and the backend running (scripts\start.ps1).
$root = Split-Path $PSScriptRoot
docker compose --project-directory $root exec -T api python -m evals.chat
exit $LASTEXITCODE
