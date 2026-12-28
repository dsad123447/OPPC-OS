#requires -Version 7.3
# Anonymous verification by default. Only -PublishDraft can change GitHub.
[CmdletBinding(DefaultParameterSetName='Verify')]
param(
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][ValidatePattern('^v\d{1,4}\.\d{1,4}\.\d{1,4}(?:-[a-zA-Z0-9.-]{1,36})?$')][string]$Tag,
    [Parameter(Mandatory)][ValidateSet('preview','stable')][string]$Channel,
    [string]$InstallerDirectory,
    [Parameter(Mandatory,ParameterSetName='Publish')][switch]$PublishDraft,
    [Parameter(Mandatory,ParameterSetName='Publish')][long]$ReleaseId,
    [Parameter(Mandatory,ParameterSetName='Publish')][ValidateLength(1,480)][string]$Notes
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$project = 'dsad123447/OPPC-OS'
$api = "https://api.github.com/repos/$project"
$preview = $Channel -eq 'preview'
$deb = Get-Item -LiteralPath $Package
$json = Join-Path $deb.DirectoryName 'OPPC-armhf.json'
$meta = py -3.11 -I "$PSScriptRoot/../source/build/release_meta.py" $deb.FullName
if ($LASTEXITCODE) { throw 'Invalid OPPC package' }
$meta = $meta | ConvertFrom-Json
$prefix = "https://github.com/$project/releases/download/$Tag/"
$stem = $deb.Name -creplace '-armhf\.deb$',''
$installers = 'OrangePi-PC.exe','Linux.zip','macOS.zip','USB.exe'
function Confirm-OppcReadme([string]$Text) {
    $version = [regex]::Escape(($Tag.Split('-')[0]).TrimStart('v'))
    if ($Text -notmatch "(?m)^# OPPC OS v?$version(?:\s|$)") {
        throw 'Update the version in the main README.md heading.'
    }
    if (!$Text.Contains($prefix + $deb.Name) -or !$Text.Contains($prefix + 'OPPC-armhf.json')) {
        throw 'Update both the DEB and signature links in README.md.'
    }
    if ($PublishDraft -or $InstallerDirectory) {
        foreach ($suffix in ($installers + 'SHA256SUMS.txt')) {
            if (!$Text.Contains("$prefix$stem-$suffix")) { throw "Update the $suffix link in README.md." }
        }
    }
}
function Confirm-OppcHomepage {
    $homepage = Invoke-RestMethod -Uri "$api/readme" -TimeoutSec 30
    Confirm-OppcReadme ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($homepage.content)))
}
Confirm-OppcReadme (Get-Content -Raw -LiteralPath "$PSScriptRoot/../README.md")
if ($PublishDraft -and !(Test-Path -LiteralPath $json)) {
    & "$PSScriptRoot/SignRelease.ps1" -Package $deb.FullName -Tag $Tag -Channel $Channel -Notes $Notes
}
$envelope = Get-Item -LiteralPath $json
if ($envelope.Length -gt 8192) { throw 'Manifest exceeds the Update Center limit' }
$wrapper = Get-Content -Raw -LiteralPath $json | ConvertFrom-Json
if (($wrapper.PSObject.Properties.Name | Sort-Object) -join ',' -cne 'data,signature') { throw 'Invalid envelope' }
$data = [Convert]::FromBase64String($wrapper.data)
$sig = [Convert]::FromBase64String($wrapper.signature)
$rsa = [Security.Cryptography.RSA]::Create()
try {
    $rsa.ImportFromPem((Get-Content -Raw -LiteralPath "$PSScriptRoot/../source/desktop/usr/lib/lad/github-release.pem"))
    if ($sig.Length -ne 384 -or !$rsa.VerifyData($data,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)) {
        throw 'Invalid OPPC release signature'
    }
} finally { $rsa.Dispose() }
$m = [Text.Encoding]::UTF8.GetString($data) | ConvertFrom-Json
if ($m.format -ne 2 -or $m.repo -cne $project -or $m.tag -cne $Tag -or
    $m.prerelease -isnot [bool] -or $m.prerelease -ne $preview -or
    $m.package -cne 'lad-desktop' -or $m.architecture -cne 'armhf' -or
    $m.version -cne $meta.version -or $m.file -cne $meta.file -or
    $m.size -ne $meta.size -or $m.sha256 -cne $meta.sha256 -or
    $m.notes -isnot [string] -or $m.notes.Length -gt 480 -or ($PublishDraft -and $m.notes -cne $Notes)) {
    throw 'Signed metadata does not match the selected release'
}
$expected = @{}
$expected[$deb.Name] = "sha256:$($meta.sha256)"
$expected[$envelope.Name] = 'sha256:' + (Get-FileHash -LiteralPath $json -Algorithm SHA256).Hash.ToLowerInvariant()
$files = @($deb,$envelope)
if ($PublishDraft -or $InstallerDirectory) {
    if (!$InstallerDirectory) { $InstallerDirectory = $deb.DirectoryName }
    $sums = Get-Item -LiteralPath (Join-Path $InstallerDirectory "$stem-SHA256SUMS.txt")
    $checks = Get-Content -LiteralPath $sums.FullName
    if ($checks.Count -ne ($files.Count + $installers.Count)) { throw 'Unexpected installer checksum count' }
    foreach ($suffix in $installers) {
        $file = Get-Item -LiteralPath (Join-Path $InstallerDirectory "$stem-$suffix")
        $files += $file
        $expected[$file.Name] = 'sha256:' + (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    foreach ($file in $files) {
        if ($checks -cnotcontains ($expected[$file.Name].Substring(7) + '  ' + $file.Name)) {
            throw "Rebuild the complete installer set for $($file.Name)"
        }
    }
    $files += $sums
    $expected[$sums.Name] = 'sha256:' + (Get-FileHash -LiteralPath $sums.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Confirm-OppcAssets($Release) {
    if ($Release.tag_name -cne $Tag -or $Release.prerelease -ne $preview) { throw 'Unexpected release channel or tag' }
    foreach ($file in $files) {
        $items = @($Release.assets | Where-Object name -CEQ $file.Name)
        if ($items.Count -ne 1 -or $items[0].state -ne 'uploaded' -or $items[0].size -ne $file.Length -or
            $items[0].digest -cne $expected[$file.Name]) { throw "Missing or mismatched asset $($file.Name)" }
    }
}

if ($PublishDraft) {
    $credentials = "protocol=https`nhost=github.com`nusername=dsad123447`n`n" | git -C $PSScriptRoot credential fill
    if ($LASTEXITCODE) { throw 'GitHub authorization unavailable' }
    $secret = $credentials | Where-Object { $_.StartsWith('password=') }
    if (!$secret) { throw 'GitHub authorization unavailable' }
    $request = @{ Headers=@{Authorization='Bearer ' + $secret.Substring(9)}; MaximumRedirection=0; TimeoutSec=1800 }
    $endpoint = "$api/releases/$ReleaseId"
    $release = Invoke-RestMethod @request -Uri $endpoint
    if (!$release.draft -or $release.tag_name -cne $Tag -or $release.prerelease -ne $preview) {
        throw 'Expected an unpublished draft with the exact tag and channel'
    }
    foreach ($file in $files) {
        $asset = @($release.assets | Where-Object name -CEQ $file.Name)
        if ($asset.Count -eq 0) {
            $upload = "https://uploads.github.com/repos/$project/releases/$ReleaseId/assets?name=" + [Uri]::EscapeDataString($file.Name)
            $asset = @(Invoke-RestMethod @request -Method Post -Uri $upload -ContentType 'application/octet-stream' -InFile $file.FullName)
        }
        if ($asset.Count -ne 1 -or $asset[0].digest -cne $expected[$file.Name]) { throw "Asset mismatch for $($file.Name)" }
    }
    $release = Invoke-RestMethod @request -Uri $endpoint
    if (!$release.draft) { throw 'Draft changed during the upload' }
    Confirm-OppcAssets $release
    Confirm-OppcHomepage
    $body = @{draft=$false;prerelease=$preview;make_latest=$(if ($preview) {'false'} else {'true'})} | ConvertTo-Json -Compress
    $null = Invoke-RestMethod @request -Uri $endpoint -Method Patch -ContentType 'application/json' -Body $body
}

# Query the same anonymous release feed as the board.
$feed = Invoke-RestMethod -Uri "$api/releases?per_page=30" -TimeoutSec 30
$public = @($feed | Where-Object { !$_.draft -and $_.published_at -and
    (!$_.prerelease -or $preview) -and $_.tag_name -cmatch '^v\d{1,4}\.\d{1,4}\.\d{1,4}(?:-[a-zA-Z0-9.-]{1,36})?$' -and
    @($_.assets | Where-Object name -CEQ 'OPPC-armhf.json').Count } | Sort-Object published_at -Descending)
if (!$public.Count -or $public[0].tag_name -cne $Tag) { throw 'Target release is not visible as the newest signed update yet' }
Confirm-OppcAssets $public[0]
Confirm-OppcHomepage
Write-Output "OPPC_UPDATE_OK $Tag $Channel $($meta.version) $($meta.sha256)"
