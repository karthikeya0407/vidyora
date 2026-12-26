# Run once on a new computer: creates .env and installs the website's libraries.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot

$envFile = Join-Path $root '.env'
if (Test-Path $envFile) {
    Write-Host '.env already exists, so it was left unchanged.'
} else {
    $bytes = [byte[]]::new(24)
    $random = [Security.Cryptography.RandomNumberGenerator]::Create()
    $random.GetBytes($bytes)
    $random.Dispose()
    $password = -join ($bytes | ForEach-Object { $_.ToString('x2') })
    $text = [IO.File]::ReadAllText((Join-Path $root '.env.example'))
    [IO.File]::WriteAllText($envFile, $text.Replace('POSTGRES_PASSWORD=change-me', "POSTGRES_PASSWORD=$password"))
    Write-Host 'Created .env with a new random database password.'
}

npm --prefix (Join-Path $root 'apps/web') ci
if ($LASTEXITCODE -ne 0) { throw 'Installing the website libraries failed.' }
Write-Host 'Setup finished. Next: .\scripts\start.ps1'
