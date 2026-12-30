# Saves a locked copy of the online database (Neon) in backups\online, after proving that it can be
# restored. Windows runs it every day, once scripts\setup-online-backup.ps1 has been run.
#
# The unlocked data only ever exists in memory. This computer can lock copies but not open them:
# that needs the backup password, which is saved nowhere.
#Requires -Version 7.4
param(
    [string]$Folder = (Join-Path (Split-Path $PSScriptRoot) 'backups\online'),
    [string]$Network = 'bridge', # another one only for rehearsals
    [switch]$Daily # shows a message window if something goes wrong
)
$ErrorActionPreference = 'Stop'
$failed = $null
$keepDays = 29 # the privacy page promises at most 30, and the next run is a day later
$helper = 'vidyora-online-backup'
$status = Join-Path $Folder 'last-result.txt'

# Everything happens inside one database session, so that the copy and the numbers describe the same moment.
$dumpSql = @'
\set ON_ERROR_STOP on
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT pg_export_snapshot() AS moment \gset
\setenv MOMENT :moment
\o /work/roles.sql
SELECT format('CREATE ROLE %I;', rolname) FROM pg_roles WHERE rolname !~ '^pg_' AND rolname <> 'postgres';
\o /work/before
COUNT_SQL
\o
\! pg_dump --format=custom --snapshot="$MOMENT" --exclude-schema='neon*' --exclude-extension='neon*' --file=/work/copy.dump && touch /work/dumped
COMMIT;
'@
$countSql = @'
SELECT count(*), sum((xpath('//n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I', tablename), false, true, '')))[1]::text::bigint)
FROM pg_tables WHERE schemaname = 'public';
'@

function Invoke-Helper([string]$What, [string]$Command, [string]$Text = '', [string[]]$Names = @()) {
    $output = $Text | docker exec -i @($Names | ForEach-Object { '-e'; $_ }) $helper sh -c $Command 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { throw "$What $(($output.Trim() -split "`n" | Select-Object -Last 2) -join ' ')" }
    $output.Trim()
}

function Read-FromHelper([string]$Path) {
    $start = [Diagnostics.ProcessStartInfo]::new('docker')
    'exec', $helper, 'cat', $Path | ForEach-Object { $start.ArgumentList.Add($_) }
    $start.RedirectStandardOutput = $true
    $start.CreateNoWindow = $true
    $process = [Diagnostics.Process]::Start($start)
    $memory = [IO.MemoryStream]::new()
    $process.StandardOutput.BaseStream.CopyTo($memory)
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) { throw 'The copy could not be read.' }
    , $memory.ToArray()
}

# The file holds: a name, the password-protected private key, the locked one-time key, and the locked data.
function Save-Locked([byte[]]$Data, [string]$File) {
    $rsa = [Security.Cryptography.RSA]::Create()
    $rsa.ImportFromPem([IO.File]::ReadAllText((Join-Path $Folder 'lock.pem')))
    $private = [IO.File]::ReadAllBytes((Join-Path $Folder 'key.pem'))
    $key = [Security.Cryptography.RandomNumberGenerator]::GetBytes(32)
    $nonce = [Security.Cryptography.RandomNumberGenerator]::GetBytes(12)
    $wrapped = $rsa.Encrypt($key, [Security.Cryptography.RSAEncryptionPadding]::OaepSHA256)
    $locked = [byte[]]::new($Data.Length)
    $tag = [byte[]]::new(16)
    $aes = [Security.Cryptography.AesGcm]::new($key, 16)
    $aes.Encrypt($nonce, $Data, $locked, $tag)

    $part = "$File.part"
    $writer = [IO.BinaryWriter]::new([IO.File]::Create($part))
    try {
        $writer.Write([Text.Encoding]::ASCII.GetBytes('VIDYORA1'))
        $writer.Write([int]$private.Length); $writer.Write($private)
        $writer.Write([int]$wrapped.Length); $writer.Write($wrapped)
        $writer.Write($nonce); $writer.Write($tag); $writer.Write($locked)
    } finally { $writer.Dispose() }

    # Read it back from the disk and open it with the one-time key, before that key is forgotten.
    $saved = [IO.File]::ReadAllBytes($part)
    [Array]::Copy($saved, $saved.Length - $Data.Length, $locked, 0, $Data.Length)
    $opened = [byte[]]::new($Data.Length)
    $aes.Decrypt($nonce, $locked, $tag, $opened)
    if (-not [Linq.Enumerable]::SequenceEqual($opened, $Data)) { throw 'The locked copy is damaged.' }
    Move-Item $part $File
}

$alone = [Threading.Mutex]::new($false, 'vidyora-online-backup')
if (-not $alone.WaitOne(0)) { Write-Host 'Another backup is already running.'; exit 1 }
try {
    if (-not (Test-Path (Join-Path $Folder 'settings.xml'))) { throw 'Run .\scripts\setup-online-backup.ps1 first.' }
    $settings = Import-Clixml (Join-Path $Folder 'settings.xml')

    docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        docker desktop start *> $null
        docker info *> $null
        if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop did not start.' }
    }

    # A separate, empty database server that lives in memory and disappears afterwards.
    docker rm -f $helper *> $null
    $env:POSTGRES_PASSWORD = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
    docker run -d --rm --name $helper --network $Network --memory 2g -e POSTGRES_PASSWORD `
        --tmpfs /var/lib/postgresql --tmpfs /work:mode=1777 pgvector/pgvector:pg18 *> $null
    if ($LASTEXITCODE -ne 0) { throw 'The helper database could not start.' }
    [IO.File]::ReadAllText((Join-Path $Folder 'certificates.pem')) | docker exec -i $helper sh -c 'cat > /work/certificates.pem'
    Invoke-Helper 'The helper database did not become ready.' 'for i in $(seq 60); do pg_isready -q -h 127.0.0.1 && exit 0; sleep 1; done; exit 1' | Out-Null

    $env:PGHOST = $settings.Server
    $env:PGDATABASE = $settings.Database
    $env:PGUSER = $settings.User
    $env:PGPASSWORD = [Net.NetworkCredential]::new('', $settings.Password).Password
    $env:PGSSLMODE = 'verify-full'
    $env:PGSSLROOTCERT = '/work/certificates.pem'
    $env:PGCONNECT_TIMEOUT = '30'
    $names = 'PGHOST', 'PGDATABASE', 'PGUSER', 'PGPASSWORD', 'PGSSLMODE', 'PGSSLROOTCERT', 'PGCONNECT_TIMEOUT'
    Invoke-Helper 'The online database could not be copied.' 'psql -XqAt && test -f /work/dumped' $dumpSql.Replace('COUNT_SQL', $countSql) $names | Out-Null

    # A copy that was never restored may be useless.
    Invoke-Helper 'The copy could not be restored.' ('psql -XqU postgres -v ON_ERROR_STOP=1 -f /work/roles.sql && createdb -U postgres restored' +
        ' && pg_restore -U postgres --exit-on-error -d restored /work/copy.dump') | Out-Null
    $before = Invoke-Helper 'The numbers are missing.' 'cat /work/before'
    $after = Invoke-Helper 'The restored copy could not be counted.' 'psql -XqAtU postgres -v ON_ERROR_STOP=1 -d restored' $countSql
    $tables, $rows = $before -split '\|'
    if (-not [long]$rows -or $before -ne $after) { throw "The restored copy differs ($before and $after)." }

    $file = Join-Path $Folder "vidyora-online-$(Get-Date -Format 'yyyyMMdd-HHmmss').locked"
    Save-Locked (Read-FromHelper '/work/copy.dump') $file
    $message = "Saved, test-restored and locked: $tables tables, $rows rows. File: $file"
    Set-Content $status "$(Get-Date -Format 'yyyy-MM-dd HH:mm')  $message"
    Write-Host $message -ForegroundColor Green
} catch {
    $message = "The online backup did not work. $($_.Exception.Message)"
    if (Test-Path $Folder) { Set-Content $status "$(Get-Date -Format 'yyyy-MM-dd HH:mm')  $message" }
    Write-Host $message -ForegroundColor Yellow
    $failed = $message
} finally {
    Get-ChildItem $Folder -Filter '*.part' -ErrorAction Ignore | Remove-Item
    # Also after a failure, as promised. Only our own copies, by their exact name.
    Get-ChildItem $Folder -File -ErrorAction Ignore |
        Where-Object { $_.Name -match '^vidyora-online-\d{8}-\d{6}\.locked$' -and $_.LastWriteTime -lt (Get-Date).AddDays(-$keepDays) } |
        Remove-Item
    docker rm -f $helper *> $null
    'POSTGRES_PASSWORD', 'PGPASSWORD', 'PGHOST', 'PGDATABASE', 'PGUSER', 'PGSSLMODE', 'PGSSLROOTCERT', 'PGCONNECT_TIMEOUT' |
        ForEach-Object { Remove-Item "env:$_" -ErrorAction Ignore }
    $alone.ReleaseMutex()
}
if (-not $failed) { exit 0 }
# Only now, when nothing unlocked is left in memory.
if ($Daily) {
    (New-Object -ComObject WScript.Shell).Popup("$failed`n`nEarlier copies are safe. Ask Claude for help if this happens again.", 1800, 'VIDYORA backup', 48) | Out-Null
}
exit 1
