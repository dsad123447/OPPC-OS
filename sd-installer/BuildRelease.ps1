# Build the Windows, Linux and macOS Orange Pi installers from the same sealed image.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$ImagePath,
    [Parameter(Mandatory)][string]$UpdatePath,
    [Parameter(Mandatory)][string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
$dest = [IO.Path]::GetFullPath($OutputDirectory)
$deb = Get-Item -LiteralPath $UpdatePath
$image = (Resolve-Path -LiteralPath $ImagePath).Path
$prefix = $deb.Name -replace '-armhf\.deb$',''
if ($deb.Name -cne "$prefix-armhf.deb" -or $prefix -notmatch '^OPPC-v[\w.+~-]+$') { throw 'Unexpected installer package name' }
& "$PSScriptRoot/BuildPair.ps1" -ImagePath $image -UpdatePath $deb.FullName -OutputDirectory $dest
py -3.11 -B -X utf8 "$PSScriptRoot/../unix-installer/build.py" $image $deb.FullName $dest
if ($LASTEXITCODE) { throw 'Linux or macOS build failed' }

# Exercise the Windows writer, including a deliberate corruption of the test file.
$testDir = Join-Path (Split-Path -Parent $dest) ("test-" + [guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($testDir) | Out-Null
$test = Join-Path $testDir 'ImageTest.exe'
$disk = Join-Path $testDir 'virtual-card.img'
try {
    & "$env:windir/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /target:exe /platform:x64 /optimize+ /codepage:65001 "/out:$test" /reference:System.Management.dll "$PSScriptRoot\Image.cs" "$PSScriptRoot\Media.cs" "$PSScriptRoot\RawStream.cs" "$PSScriptRoot\Test.cs"
    if ($LASTEXITCODE) { throw 'Failed to build image test' }
    & $test "$dest/$prefix-OrangePi-PC.exe" $disk
    if ($LASTEXITCODE) { throw 'Image write or readback failed' }
} finally {
    foreach ($path in @($test,$disk,"$disk.backup","$disk.backup.partial")) {
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    }
    [IO.Directory]::Delete($testDir)
}
$files = @("$prefix-OrangePi-PC.exe","$prefix-Linux.zip","$prefix-macOS.zip","$prefix-USB.exe",$deb.Name,'OPPC-armhf.json')
$lines = foreach ($name in $files) {
    (Get-FileHash -LiteralPath (Join-Path $dest $name) -Algorithm SHA256).Hash.ToLowerInvariant() + '  ' + $name
}
[IO.File]::WriteAllText("$dest/$prefix-SHA256SUMS.txt",($lines -join [char]10) + [char]10,[Text.Encoding]::ASCII)
Write-Output "INSTALLERS_READY $prefix"
