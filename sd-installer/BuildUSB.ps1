param([Parameter(Mandatory=$true)][string]$UpdatePath,[Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference='Stop'
$src=(Resolve-Path $UpdatePath).Path
$dest=[IO.Path]::GetFullPath($OutputPath)
if(Test-Path $dest){throw 'Output exists'}
$hash=(Get-FileHash $src).Hash.ToLowerInvariant()
if(!(Select-String -Path "$PSScriptRoot/Update.cs" -SimpleMatch $hash -Quiet)){throw 'Unexpected update package'}
Push-Location $PSScriptRoot
try {
 & "$env:windir/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/out:$dest" "/resource:$src,oppc.deb" /reference:System.Management.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Image.cs Media.cs RawStream.cs Update.cs App.cs
 if($LASTEXITCODE){throw 'Compilation failed'}
} finally {Pop-Location}
