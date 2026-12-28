# Prepares the online database at Neon: the tables, the careers, jobs and study resources, and the
# restricted account that the online backend uses. Safe to run again, and needed after every update
# that changes the database.
#
# It asks for Neon's connection string, which stays hidden and is never saved. The settings that Render
# and Vercel need are saved in .env.online, only on this computer. Never share that file.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$settingsFile = Join-Path $root '.env.online'
$certificates = '/etc/ssl/certs/ca-certificates.crt' # inside the container, and on Render

function New-Secret {
    # Neon refuses easy passwords, such as ones with the same letter three times in a row.
    $letters = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'
    do {
        $secret = -join (1..40 | ForEach-Object { $letters[[Security.Cryptography.RandomNumberGenerator]::GetInt32($letters.Length)] })
    } while ($secret -match '(.)\1\1' -or $secret -notmatch '\d')
    $secret
}

function Stop-Kindly([string] $message) {
    Write-Host $message -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path (Join-Path $root '.env'))) { Stop-Kindly 'Run .\scripts\setup.ps1 first.' }
docker info *> $null
if ($LASTEXITCODE -ne 0) { Stop-Kindly 'Open Docker Desktop, wait until it is ready, then run this again.' }

Write-Host 'In Neon, press "Connect" and copy the connection string. It starts with postgresql://'
$hidden = Read-Host 'Paste it here, then press Enter. It stays hidden' -AsSecureString
$text = [Net.NetworkCredential]::new('', $hidden).Password.Trim()
# Neon can also show it as a command: psql 'postgresql://...'
$text = ($text -replace '^psql\s+', '').Trim("'", '"', ' ')

$parts = [regex]::Match($text, '^postgres(?:ql)?://(?<user>[^:@/]+):(?<password>[^@/]+)@(?<host>[A-Za-z0-9.-]+)(?::(?<port>\d+))?/(?<name>[^?/]+)(?:\?.*)?$')
if (-not $parts.Success) {
    Stop-Kindly 'That is not a complete connection string. In Neon, show the password first, then copy it again. Nothing was changed.'
}
# The usual address goes through a "pooler", which does not suit changes to the tables.
$server = $parts.Groups['host'].Value.ToLowerInvariant() -replace '^([^.]+)-pooler\.', '$1.'
if (-not $server.EndsWith('.neon.tech')) { Stop-Kindly 'That address is not at Neon (neon.tech). Nothing was changed.' }
$owner = [Uri]::UnescapeDataString($parts.Groups['user'].Value)
$ownerPassword = [Uri]::UnescapeDataString($parts.Groups['password'].Value)
$database = [Uri]::UnescapeDataString($parts.Groups['name'].Value)
if ($owner -eq 'vidyora_app') { Stop-Kindly "Choose Neon's main account, usually neondb_owner, not vidyora_app. Nothing was changed." }

# Keep earlier secrets, or Render and Vercel would stop working after a second run.
$saved = @{}
if (Test-Path $settingsFile) {
    foreach ($line in [IO.File]::ReadAllLines($settingsFile)) {
        if ($line -match '^([A-Z_]+)=(.*)$') { $saved[$Matches[1]] = $Matches[2] }
    }
    if ($saved['POSTGRES_HOST'] -ne $server -or $saved['POSTGRES_DB'] -ne $database) {
        Stop-Kindly ".env.online belongs to another database ($($saved['POSTGRES_HOST'])). If you really want to change, rename that file first. Nothing was changed."
    }
    if (-not $saved['POSTGRES_PASSWORD'] -or -not $saved['PROXY_SECRET']) { Stop-Kindly '.env.online is damaged: a secret is missing. Nothing was changed.' }
} else {
    $saved = @{ POSTGRES_PASSWORD = New-Secret; PROXY_SECRET = New-Secret }
}

# Runs one step inside Docker. Secrets travel as settings, never in the command, and are hidden in messages.
function Invoke-Step([string] $user, [string] $password, [string[]] $command) {
    $given = @{
        POSTGRES_HOST = $server; POSTGRES_PORT = '5432'; POSTGRES_DB = $database; POSTGRES_USER = $user
        POSTGRES_PASSWORD = $password; APP_DB_PASSWORD = $saved['POSTGRES_PASSWORD']
        POSTGRES_SSLMODE = 'verify-full'; PGSSLROOTCERT = $certificates
    }
    $before = @{}
    $names = foreach ($name in $given.Keys) {
        $before[$name] = [Environment]::GetEnvironmentVariable($name)
        [Environment]::SetEnvironmentVariable($name, $given[$name])
        '-e'; $name
    }
    try {
        $output = docker compose --project-directory $root run --rm -T --no-deps @names migrate @command 2>&1 | Out-String
        $worked = $LASTEXITCODE -eq 0
    } finally {
        foreach ($name in $given.Keys) { [Environment]::SetEnvironmentVariable($name, $before[$name]) }
    }
    foreach ($secret in $ownerPassword, $saved['POSTGRES_PASSWORD']) { $output = $output.Replace($secret, '(hidden)') }
    $worked, $output
}

function Show-Problem([string] $output) {
    $reason = switch -Regex ($output) {
        'password authentication failed' { 'Neon did not accept the password. Copy the connection string again.'; break }
        'certificate verify failed' { 'The address could not prove that it is Neon, so nothing was sent. Try another internet connection.'; break }
        'could not translate host name|failed to resolve|Name or service not known' { 'Neon was not found. Check your internet connection and copy the connection string again.'; break }
        default { (($output.Trim() -split "`n" | Where-Object { $_ -match 'Error|error|powers|visible' } | Select-Object -Last 3) -join "`n") }
    }
    Write-Host $reason
}

Write-Host 'Preparing the online database. This can take a few minutes.'
$worked, $output = Invoke-Step $owner $ownerPassword @('python', '-m', 'vidyora.core.prepare_database')
if (-not $worked) {
    Show-Problem $output
    Stop-Kindly 'The database is not ready. You can run this again after fixing it.'
}

# Prove that the restricted account works, and that it sees no student without a login.
$look = @'
from sqlalchemy import create_engine, text
from vidyora.core.settings import get_settings
with create_engine(get_settings().database_url).connect() as c:
    count = lambda table: c.scalar(text(f"SELECT count(*) FROM {table}"))
    assert count("student_profiles") == 0, "students are visible without a login"
    print(f"READY {count('careers')} careers, {count('jobs')} jobs, {count('resources')} study resources")
'@
$worked, $output = Invoke-Step 'vidyora_app' $saved['POSTGRES_PASSWORD'] @('python', '-c', $look)
$ready = [regex]::Match($output, 'READY (.+)')
if (-not $worked -or -not $ready.Success) {
    Show-Problem $output
    Stop-Kindly 'The tables are ready, but the restricted account does not work yet.'
}
# Saved only now, so a failed first try leaves nothing behind.
if (-not (Test-Path $settingsFile)) {
    [IO.File]::WriteAllLines($settingsFile, [string[]]@(
            '# Settings for the online backend. Only on this computer. Never share or upload this file.'
            '# What each one means: docs/HOSTING.md'
            'ENVIRONMENT=production'
            "POSTGRES_HOST=$server"
            "POSTGRES_DB=$database"
            'POSTGRES_USER=vidyora_app'
            "POSTGRES_PASSWORD=$($saved['POSTGRES_PASSWORD'])"
            'POSTGRES_SSLMODE=verify-full'
            "PGSSLROOTCERT=$certificates"
            "PROXY_SECRET=$($saved['PROXY_SECRET'])"
            'PDF_LARGEST_MB=4'
            'PDF_SPACE_MB=20'
            'NEWS_IN_BACKEND=true'
            'LIGHT_PASSWORDS=true'
        ))
}
Write-Host "Done. The online database has $($ready.Groups[1].Value.Trim())." -ForegroundColor Green
Write-Host 'The settings for Render are in .env.online on this computer. Never share that file.'
