# Asks the real AI twenty test questions and writes a report to read. Costs a few cents.
# Needs AI_API_KEY in .env and the backend running (scripts\start.ps1).
$root = Split-Path $PSScriptRoot
docker compose --project-directory $root exec -T api python -m evals.advice
exit $LASTEXITCODE
