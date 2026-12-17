param([Parameter(Mandatory=$true)][string]$UpdatePath, [Parameter(Mandatory=$true)][string]$ImagePath, [Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$firmware = (Resolve-Path -LiteralPath $ImagePath).Path
$dest = [IO.Path]::GetFullPath($OutputPath)
if ((Get-FileHash -LiteralPath $firmware -Algorithm SHA256).Hash -ne '7e8034d24f93bf184c861bfc56d50692702d650a1829a6ff15186cbe7d31b74b') { throw 'Unexpected firmware.' }
$update = (Resolve-Path -LiteralPath $UpdatePath).Path
if ((Get-FileHash -LiteralPath $update).Hash -ne '710484e7d2c7bee6b4cf3b8b0a77e20fe8dd967c5d232a12e617e39c2e617958') { throw 'Unexpected desktop package.' }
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
