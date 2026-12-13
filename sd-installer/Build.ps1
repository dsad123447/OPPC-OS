param([Parameter(Mandatory=$true)][string]$UpdatePath, [Parameter(Mandatory=$true)][string]$ImagePath, [Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$firmware = (Resolve-Path -LiteralPath $ImagePath).Path
$dest = [IO.Path]::GetFullPath($OutputPath)
if ((Get-FileHash -LiteralPath $firmware -Algorithm SHA256).Hash -ne 'e054a71d9d61032dfdb34bc2c008595b9a45e783e492367372b5d83317236ad3') { throw 'Unexpected firmware.' }
$update = (Resolve-Path -LiteralPath $UpdatePath).Path
if ((Get-FileHash -LiteralPath $update).Hash -ne '815fdd95ca9af32b6a889ea570c8e1cb4ce160eed7c0b7993798bd9456a00d76') { throw 'Unexpected desktop package.' }
$cc = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
Push-Location $PSScriptRoot
try {
    & $cc /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /out:Lad.exe "/resource:$update,oppc.deb" /reference:System.Management.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Image.cs Media.cs RawStream.cs Update.cs App.cs
    if ($LASTEXITCODE) { throw 'Compiler failed.' }
    $out = [IO.File]::Open($dest, 'CreateNew', 'Write', 'None')
    try {
        foreach ($path in @((Join-Path $PSScriptRoot 'Lad.exe'), $firmware)) {
            $inputFile = [IO.File]::OpenRead($path)
            try { $inputFile.CopyTo($out, 1048576) } finally { $inputFile.Dispose() }
        }
        $out.Flush($true)
    } finally { $out.Dispose() }
} finally { Pop-Location }
