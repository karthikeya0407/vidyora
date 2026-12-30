# Sets up the daily backup of the online database (Neon) on this computer. Run it once.
#
# It asks for Neon's connection string, which stays hidden and is never saved, and for a new backup
# password. It makes an account at Neon that can only read, takes a first copy, and tells Windows to
# repeat that every day. Safe to run again, for example to choose a new password for future copies.
#Requires -Version 7.4
param(
    [string]$Folder = (Join-Path (Split-Path $PSScriptRoot) 'backups\online'),
    [string]$Network = 'bridge', # another one only for rehearsals
    [string]$TaskName = 'VIDYORA online backup',
    [string]$At = '20:00'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$user = 'vidyora_backup'

function Stop-Kindly([string]$Message) {
    Write-Host $Message -ForegroundColor Yellow
    exit 1
}
function Show([securestring]$Hidden) { [Net.NetworkCredential]::new('', $Hidden).Password }

docker info *> $null
if ($LASTEXITCODE -ne 0) { Stop-Kindly 'Open Docker Desktop, wait until it is ready, then run this again.' }

Write-Host 'Step 1 of 2. In Neon, press "Connect", show the password and copy the connection string. It starts with postgresql://'
$text = (Show (Read-Host 'Paste it here, then press Enter. It stays hidden' -AsSecureString)).Trim()
$text = ($text -replace '^psql\s+', '').Trim("'", '"', ' ')
$parts = [regex]::Match($text, '^postgres(?:ql)?://(?<user>[^:@/]+):(?<password>[^@/]+)@(?<host>[A-Za-z0-9.-]+)(?::\d+)?/(?<name>[^?/]+)(?:\?.*)?$')
if (-not $parts.Success) { Stop-Kindly 'That is not a complete connection string. In Neon, show the password first, then copy it again. Nothing was changed.' }
# The usual address goes through a "pooler", which does not suit backups.
$server = $parts.Groups['host'].Value.ToLowerInvariant() -replace '^([^.]+)-pooler\.', '$1.'
$database = [Uri]::UnescapeDataString($parts.Groups['name'].Value)
$owner = [Uri]::UnescapeDataString($parts.Groups['user'].Value)
$ownerPassword = [Uri]::UnescapeDataString($parts.Groups['password'].Value)
if (-not $server.EndsWith('.neon.tech')) { Stop-Kindly 'That address is not at Neon (neon.tech). Nothing was changed.' }
if ($owner -in 'vidyora_app', $user) { Stop-Kindly "Choose Neon's main account, usually neondb_owner. Nothing was changed." }
$online = Join-Path $root '.env.online'
if ($Network -eq 'bridge' -and (Test-Path $online)) {
    $lines = [IO.File]::ReadAllLines($online)
    if ("POSTGRES_HOST=$server" -notin $lines -or "POSTGRES_DB=$database" -notin $lines) {
        Stop-Kindly 'That is not the database the website uses. In Neon, open the VIDYORA project and copy its connection string. Nothing was changed.'
    }
}

Write-Host "`nStep 2 of 2. Choose a backup password with at least 12 characters. Four unrelated words work well."
Write-Host 'Write it on paper first. Without it, nobody can ever open the copies.'
do {
    $password = Read-Host 'Backup password. It stays hidden' -AsSecureString
    $problem = if ((Show $password).Length -lt 12) { 'That is too short.' }
    elseif ((Show $password) -cne (Show (Read-Host 'The same password again' -AsSecureString))) { 'The two are different.' }
    if ($problem) { Write-Host "$problem Try again." -ForegroundColor Yellow }
} while ($problem)

Write-Host "`nMaking the account that can only read..."
$letters = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'
do { # Neon refuses the same letter three times in a row
    $secret = -join (1..40 | ForEach-Object { $letters[[Security.Cryptography.RandomNumberGenerator]::GetInt32($letters.Length)] })
} while ($secret -match '(.)\1\1' -or $secret -notmatch '\d')

# "BYPASSRLS" lets it copy every student's rows. Reading is all it is ever allowed to do.
$accountSql = @'
\set ON_ERROR_STOP on
\getenv secret BACKUP_SECRET
BEGIN;
SELECT 'CREATE ROLE vidyora_backup' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vidyora_backup') \gexec
ALTER ROLE vidyora_backup LOGIN BYPASSRLS PASSWORD :'secret';
ALTER ROLE vidyora_backup SET default_transaction_read_only = on;
GRANT USAGE ON SCHEMA public TO vidyora_backup;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO vidyora_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO vidyora_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO vidyora_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON SEQUENCES TO vidyora_backup;
COMMIT;
'@
New-Item -ItemType Directory -Force $Folder | Out-Null
$certificates = Join-Path $Folder 'certificates.pem'
if (-not (Test-Path $certificates)) {
    # The public list of trusted certificate makers, so that we only ever talk to the real Neon.
    $list = docker run --rm vidyora-api:dev cat /etc/ssl/certs/ca-certificates.crt | Out-String
    if ($LASTEXITCODE -ne 0) { Stop-Kindly 'Run .\scripts\start.ps1 once, then try again.' }
    [IO.File]::WriteAllText($certificates, $list)
}
$given = @{
    PGHOST = $server; PGDATABASE = $database; PGUSER = $owner; PGPASSWORD = $ownerPassword; BACKUP_SECRET = $secret
    PGSSLMODE = 'verify-full'; PGSSLROOTCERT = '/certificates.pem'; PGCONNECT_TIMEOUT = '30'
}
try {
    $names = foreach ($name in $given.Keys) { [Environment]::SetEnvironmentVariable($name, $given[$name]); '-e'; $name }
    $output = $accountSql | docker run --rm -i --network $Network @names -v "${certificates}:/certificates.pem:ro" pgvector/pgvector:pg18 psql -Xq 2>&1 | Out-String
    $worked = $LASTEXITCODE -eq 0
} finally { foreach ($name in $given.Keys) { [Environment]::SetEnvironmentVariable($name, $null) } }
if (-not $worked) {
    foreach ($hide in $ownerPassword, $secret) { $output = $output.Replace($hide, '(hidden)') }
    Write-Host $output.Trim()
    Stop-Kindly 'Neon did not accept that. Copy the connection string again and retry. No copy was made.'
}

# Windows locks this file to your Windows account.
[pscustomobject]@{ Server = $server; Database = $database; User = $user; Password = (ConvertTo-SecureString $secret -AsPlainText -Force) } |
    Export-Clixml (Join-Path $Folder 'settings.xml')
$rsa = [Security.Cryptography.RSA]::Create(3072)
$strength = [Security.Cryptography.PbeParameters]::new('Aes256Cbc', [Security.Cryptography.HashAlgorithmName]::SHA256, 600000)
[IO.File]::WriteAllText((Join-Path $Folder 'key.pem'), $rsa.ExportEncryptedPkcs8PrivateKeyPem((Show $password), $strength))
[IO.File]::WriteAllText((Join-Path $Folder 'lock.pem'), $rsa.ExportSubjectPublicKeyInfoPem())

Write-Host 'Taking the first copy. This can take a minute or two...'
& (Join-Path $PSScriptRoot 'backup-online.ps1') -Folder $Folder -Network $Network
if ($LASTEXITCODE -ne 0) { Stop-Kindly 'The daily backup is not on yet.' }
$newest = (Get-ChildItem $Folder -Filter 'vidyora-online-*.locked' | Sort-Object Name | Select-Object -Last 1).FullName
& (Join-Path $PSScriptRoot 'open-online-backup.ps1') -File $newest -Password $password -CheckOnly
if ($LASTEXITCODE -ne 0) { Stop-Kindly 'The daily backup is not on yet.' }

$program = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\pwsh.exe' # stays the same when PowerShell updates
if (-not (Test-Path $program)) { $program = (Get-Command pwsh).Source }
$extra = if ($Network -ne 'bridge') { " -Folder `"$Folder`" -Network $Network" }
$action = New-ScheduledTaskAction -Execute $program -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot 'backup-online.ps1')`" -Daily$extra"
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger (New-ScheduledTaskTrigger -Daily -At $At) -Settings $rules `
    -Description 'Saves a locked copy of the online VIDYORA database. Set up by scripts\setup-online-backup.ps1' -Force | Out-Null
Write-Host "`nDone. Windows now makes a locked copy every day at $At, or when you next use the computer." -ForegroundColor Green
Write-Host "The copies are in $Folder. Keep the password on paper, away from this computer."
