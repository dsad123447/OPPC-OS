param(
    [Parameter(Mandatory=$true)][string]$ImagePath,
    [Parameter(Mandatory=$true)][string]$UpdatePath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
# Produce one release set. Both Windows executables must export the same DEB.
$ErrorActionPreference = 'Stop'
$image = (Resolve-Path -LiteralPath $ImagePath).Path
$deb = (Resolve-Path -LiteralPath $UpdatePath).Path
$dest = [IO.Path]::GetFullPath($OutputDirectory)
if (Test-Path -LiteralPath $dest) { throw 'Choose a new release directory.' }
$name = [regex]::Match((Get-Content -Raw -LiteralPath "$PSScriptRoot/Update.cs"),'FileName\s*=\s*"([\w.-]+-armhf.deb)"').Groups[1].Value
if (!$name) { throw 'Missing release name in Update.cs' }
$prefix = $name -replace '-armhf\.deb$',''
$work = "$dest.build-$([guid]::NewGuid().ToString('N'))"
[IO.Directory]::CreateDirectory($work) | Out-Null
$full = Join-Path $work "$prefix-OrangePi-PC.exe"
$usb = Join-Path $work "$prefix-USB.exe"
$copy = Join-Path $work $name
[IO.File]::Copy($deb,$copy)
$signed = Join-Path $work 'OPPC-armhf.json'
[IO.File]::Copy((Join-Path (Split-Path -Parent $deb) 'OPPC-armhf.json'),$signed)
& "$PSScriptRoot/Build.ps1" -ImagePath $image -UpdatePath $copy -OutputPath $full
& "$PSScriptRoot/BuildUSB.ps1" -UpdatePath $copy -OutputPath $usb
$test = Join-Path $work 'ExportTest.exe'
& "$env:windir/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /platform:x64 /codepage:65001 "/out:$test" /reference:System.Windows.Forms.dll "$PSScriptRoot\ExportTest.cs"
if ($LASTEXITCODE) {throw 'ExportTest compilation failed'}
foreach ($file in @($full,$usb)) {
    & $test $file $copy $signed
    if ($LASTEXITCODE) {throw "Export mismatch in $file"}
}
Remove-Item -LiteralPath $test
@($full,$usb,$copy,$signed) | ForEach-Object {
    (Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToLowerInvariant() + '  ' + [IO.Path]::GetFileName($_)
} | Set-Content -Encoding ascii -LiteralPath "$work/$prefix-SHA256SUMS.txt"
[IO.Directory]::Move($work,$dest)
Write-Host "Release prepared at $dest"
