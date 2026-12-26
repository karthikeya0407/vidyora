# Run once on a new computer: creates .env and installs the website's libraries.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot

function New-Password {
    $bytes = [byte[]]::new(24)
    $random = [Security.Cryptography.RandomNumberGenerator]::Create()
    $random.GetBytes($bytes)
    $random.Dispose()
    -join ($bytes | ForEach-Object { $_.ToString('x2') })
}

$envFile = Join-Path $root '.env'
if (Test-Path $envFile) {
    $text = [IO.File]::ReadAllText($envFile)
    if ($text -notmatch '(?m)^APP_DB_PASSWORD=') {
        [IO.File]::WriteAllText($envFile, $text.TrimEnd() + "`n`nAPP_DB_PASSWORD=$(New-Password)`n")
        Write-Host 'Added a new setting to .env. Your other settings were left unchanged.'
    } else {
        Write-Host '.env is up to date, so it was left unchanged.'
    }
} else {
    $text = [IO.File]::ReadAllText((Join-Path $root '.env.example'))
    $text = $text.Replace('POSTGRES_PASSWORD=change-me', "POSTGRES_PASSWORD=$(New-Password)")
    $text = $text.Replace('APP_DB_PASSWORD=change-me', "APP_DB_PASSWORD=$(New-Password)")
    [IO.File]::WriteAllText($envFile, $text)
    Write-Host 'Created .env with new random database passwords.'
}

npm --prefix (Join-Path $root 'apps/web') ci
if ($LASTEXITCODE -ne 0) { throw 'Installing the website libraries failed.' }
npm --prefix (Join-Path $root 'e2e') ci
if ($LASTEXITCODE -ne 0) { throw 'Installing the browser test tools failed.' }
Write-Host 'Setup finished. Next: .\scripts\start.ps1'
