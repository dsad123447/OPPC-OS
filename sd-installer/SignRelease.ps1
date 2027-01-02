# PowerShell 7. Sign an OPPC release locally. This command never uploads it.
param(
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][ValidatePattern('^v\d{1,4}\.\d{1,4}\.\d{1,4}(?:-[a-zA-Z0-9.-]{1,36})?$')][string]$Tag,
    [Parameter(Mandatory)][ValidateLength(1,480)][string]$Notes,
    [Parameter(Mandatory)][ValidateSet('preview','stable')][string]$Channel
)
$ErrorActionPreference = 'Stop'
$path = (Resolve-Path -LiteralPath $Package).Path
$info = py -3.11 -I "$PSScriptRoot/../source/build/release_meta.py" $path
if ($LASTEXITCODE) { throw 'Failed to inspect OPPC package' }
$info = $info | ConvertFrom-Json
$dest = Join-Path (Split-Path -Parent $path) ("OPPC-"+$info.architecture+".json")
$meta = [ordered]@{
    format=2; repo='dsad123447/OPPC-OS'; tag=$Tag; prerelease=($Channel -eq 'preview')
    package='lad-desktop'; architecture=$info.architecture; version=$info.version
    file=$info.file; size=$info.size; sha256=$info.sha256; notes=$Notes
}
$bytes = [Text.Encoding]::UTF8.GetBytes(($meta | ConvertTo-Json -Compress))
$key = [System.Security.Cryptography.CngKey]::Open('OPPC-Release-Signing-v1')
$rsa = [System.Security.Cryptography.RSACng]::new($key)
try {
    $expected = Get-Content -LiteralPath "$PSScriptRoot/../source/desktop/usr/lib/lad/github-release.pem" -Raw
    if (($rsa.ExportSubjectPublicKeyInfoPem() -replace '\s','') -cne ($expected -replace '\s','')) { throw 'Wrong release key' }
    $sig = $rsa.SignData($bytes,[System.Security.Cryptography.HashAlgorithmName]::SHA256,[System.Security.Cryptography.RSASignaturePadding]::Pkcs1)
} finally {
    $rsa.Dispose()
    $key.Dispose()
}
$envelope = @{data=[Convert]::ToBase64String($bytes);signature=[Convert]::ToBase64String($sig)} | ConvertTo-Json -Compress
$stream = [IO.File]::Open($dest,'CreateNew','Write','None')
try {
    $payload = [Text.Encoding]::ASCII.GetBytes($envelope)
    $stream.Write($payload,0,$payload.Length)
} finally { $stream.Dispose() }
Write-Output "Signed $Tag $Channel $($info.version) $($info.sha256)"
