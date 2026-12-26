# Shows how many answers students found helpful. Only counts: no names, questions or answers.
# Needs the backend running (scripts\start.ps1). Practice answers are left out.
$root = Split-Path $PSScriptRoot
@'
SELECT to_char(created_at, 'YYYY-MM') AS month,
       count(*) AS answers,
       count(*) FILTER (WHERE helpful) AS helpful,
       count(*) FILTER (WHERE NOT helpful) AS not_helpful,
       count(*) FILTER (WHERE stopped) AS stopped
FROM chat_turns WHERE NOT practice GROUP BY 1 ORDER BY 1 DESC LIMIT 12;
'@ | docker compose --project-directory $root exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
exit $LASTEXITCODE
