# Asks the real AI 29 chat questions and for feedback on 8 answers, and writes two reports to read.
# Costs up to about 75 cents. Needs AI_API_KEY in .env and the backend running (scripts\start.ps1).
$root = Split-Path $PSScriptRoot
docker compose --project-directory $root exec -T api python -m evals.chat
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
docker compose --project-directory $root exec -T api python -m evals.feedback
exit $LASTEXITCODE
