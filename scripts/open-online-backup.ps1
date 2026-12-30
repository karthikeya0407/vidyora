# Opens a locked copy of the online database with the backup password. Needs nothing but the file, so it
# also works on another computer. Without -File it takes the newest copy.
# The opened file holds students' private data without a lock. Delete it as soon as it is no longer needed.
#Requires -Version 7.4
param(
    [string]$File,
    [securestring]$Password,
    [switch]$CheckOnly # only proves that the password opens it, and saves nothing
)
$ErrorActionPreference = 'Stop'
if (-not $File) {
    $folder = Join-Path (Split-Path $PSScriptRoot) 'backups\online'
    $File = (Get-ChildItem $folder -Filter 'vidyora-online-*.locked' | Sort-Object Name | Select-Object -Last 1).FullName
    if (-not $File) { Write-Host 'There is no copy yet.' -ForegroundColor Yellow; exit 1 }
}
if (-not $Password) { $Password = Read-Host 'Backup password. It stays hidden' -AsSecureString }

$reader = [IO.BinaryReader]::new([IO.File]::OpenRead((Resolve-Path $File)))
try {
    if ([Text.Encoding]::ASCII.GetString($reader.ReadBytes(8)) -ne 'VIDYORA1') { Write-Host 'This is not a VIDYORA backup.' -ForegroundColor Yellow; exit 1 }
    $private = [Text.Encoding]::ASCII.GetString($reader.ReadBytes($reader.ReadInt32()))
    $wrapped = $reader.ReadBytes($reader.ReadInt32())
    $nonce = $reader.ReadBytes(12)
    $tag = $reader.ReadBytes(16)
    $locked = $reader.ReadBytes([int]($reader.BaseStream.Length - $reader.BaseStream.Position))
} finally { $reader.Dispose() }

$rsa = [Security.Cryptography.RSA]::Create()
try { $rsa.ImportFromEncryptedPem($private, [Net.NetworkCredential]::new('', $Password).Password) }
catch { Write-Host 'That password does not open this copy.' -ForegroundColor Yellow; exit 1 }
$data = [byte[]]::new($locked.Length)
try {
    $key = $rsa.Decrypt($wrapped, [Security.Cryptography.RSAEncryptionPadding]::OaepSHA256)
    [Security.Cryptography.AesGcm]::new($key, 16).Decrypt($nonce, $locked, $tag, $data)
} catch { Write-Host 'This copy is damaged. Try another one.' -ForegroundColor Yellow; exit 1 }

if ($CheckOnly) { Write-Host 'The password opens the copy.'; exit 0 }
$opened = [IO.Path]::ChangeExtension((Resolve-Path $File).Path, '.dump')
[IO.File]::WriteAllBytes($opened, $data)
Write-Host "Opened: $opened" -ForegroundColor Green
Write-Host 'It has no lock now. Delete it when you are finished.'
exit 0
