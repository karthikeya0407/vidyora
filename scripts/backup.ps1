# Saves a safety copy of the database on this computer in backups\, then proves that it can be restored.
# The copy holds students' private data. Never send it to anyone, and never put it on GitHub.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$keepDays = 30 # the privacy page promises this
$check = 'vidyora_restore_check'

function Invoke-Database([string] $command) {
    $result = $input | docker compose --project-directory $root exec -T db sh -c $command
    if ($LASTEXITCODE -ne 0) { throw 'The database refused a step. Is VIDYORA running? Start it with .\scripts\start.ps1' }
    $result
}

# "tables|rows", to compare the original with the restored copy.
$countSql = @'
SELECT count(*), sum((xpath('//n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I', tablename), false, true, '')))[1]::text::bigint)
FROM pg_tables WHERE schemaname = 'public';
'@

$folder = Join-Path $root 'backups'
New-Item -ItemType Directory -Force $folder | Out-Null
$file = Join-Path $folder "vidyora-$(Get-Date -Format 'yyyyMMdd-HHmmss').dump"

try {
    Invoke-Database 'umask 077; pg_dump -U $POSTGRES_USER -Fc -f /tmp/vidyora.dump $POSTGRES_DB'
    $before = $countSql | Invoke-Database 'psql -v ON_ERROR_STOP=1 -U $POSTGRES_USER -d $POSTGRES_DB -At'
    docker compose --project-directory $root cp db:/tmp/vidyora.dump $file 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'The copy could not be saved.' }

    # A copy that was never restored may be useless, so restore the saved file into an empty test database.
    docker compose --project-directory $root cp $file db:/tmp/vidyora-check.dump 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'The copy could not be read back.' }
    Invoke-Database "dropdb -U `$POSTGRES_USER --if-exists $check 2>/dev/null; createdb -U `$POSTGRES_USER $check"
    Invoke-Database "pg_restore -U `$POSTGRES_USER --exit-on-error -d $check /tmp/vidyora-check.dump"
    $after = $countSql | Invoke-Database "psql -v ON_ERROR_STOP=1 -U `$POSTGRES_USER -d $check -At"
    if (-not $before -or $before -ne $after) {
        throw "The restored copy differs ($before and $after). If someone was using VIDYORA, try again."
    }
} finally {
    docker compose --project-directory $root exec -T --user root db sh -c "dropdb -U `$POSTGRES_USER --if-exists $check; rm -f /tmp/vidyora.dump /tmp/vidyora-check.dump" 2>$null
}

# Only our own old copies, by their exact name.
Get-ChildItem $folder -File |
    Where-Object { $_.Name -match '^vidyora-\d{8}-\d{6}\.dump$' -and $_.LastWriteTime -lt (Get-Date).AddDays(-$keepDays) } |
    Remove-Item
$tables, $rows = $before -split '\|'
Write-Host "Saved and test-restored: $tables tables, $rows rows. File: $file"
