# Runs every check, several at a time. Run this before saving work to Git.
# Needs PowerShell 7 and the backend running (scripts\start.ps1).
# Add -Browser to also test complete journeys in Microsoft Edge.
#Requires -Version 7
param([switch]$Browser)
$root = Split-Path $PSScriptRoot
$checks = [ordered]@{
    'Backend tests'  = 'docker compose run --rm -T --no-deps migrate pytest'
    'Backend style'  = 'docker compose exec -T api ruff check --no-cache .'
    'Backend format' = 'docker compose exec -T api ruff format --no-cache --check .'
    'Backend types'  = 'docker compose exec -T api mypy --cache-dir=/tmp/mypy'
    'Website tests'  = 'npm --prefix apps/web test'
    'Website style'  = 'npm --prefix apps/web run lint'
    'Website types'  = 'npm --prefix apps/web run typecheck'
}
$results = $checks.GetEnumerator() | ForEach-Object -ThrottleLimit 4 -Parallel {
    Set-Location $using:root
    $output = Invoke-Expression "$($_.Value) 2>&1" | Out-String
    [pscustomobject]@{ Check = $_.Key; Passed = $LASTEXITCODE -eq 0; Output = $output }
}
foreach ($result in $results) {
    Write-Host "$($result.Passed ? 'PASS' : 'FAIL')  $($result.Check)"
    if (-not $result.Passed) { Write-Host $result.Output }
}
if ($results.Passed -contains $false) { exit 1 }
if ($Browser) {
    npm --prefix (Join-Path $root 'e2e') test
    if ($LASTEXITCODE -ne 0) { exit 1 }
}
Write-Host 'All checks passed.'
