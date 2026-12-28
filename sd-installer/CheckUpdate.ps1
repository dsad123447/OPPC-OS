param([Parameter(Mandatory)][string]$UpdatePath)
$ErrorActionPreference = 'Stop'
$pins = Get-Content -Raw -LiteralPath "$PSScriptRoot/Update.cs"
$manifest = Join-Path (Split-Path -Parent $UpdatePath) 'OPPC-armhf.json'
foreach ($file in @($UpdatePath, $manifest)) {
    $name = if ($file -eq $manifest) { 'ManifestHash' } else { 'Hash' }
    $expected = [regex]::Match($pins, "string $name=" + '"([a-f0-9]{64})"').Groups[1].Value
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
        throw "Unexpected OPPC file $file"
    }
}
$manifest
