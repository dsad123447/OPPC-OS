param([Parameter(Mandatory=$true)][string]$UpdatePath, [Parameter(Mandatory=$true)][string]$ImagePath, [Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$firmware = (Resolve-Path -LiteralPath $ImagePath).Path
$dest = [IO.Path]::GetFullPath($OutputPath)
if ((Get-FileHash -LiteralPath $firmware -Algorithm SHA256).Hash -ne 'f6327619bc080ac8f59e26162520b2eda77acad5d08c18bdccf42f37f6bc99b9') { throw 'Unexpected firmware.' }
$update = (Resolve-Path -LiteralPath $UpdatePath).Path
if ((Get-FileHash -LiteralPath $update).Hash -ne '58e4c419ba85a51212f852b0a61ae4e636c9f01f49b71656f592bbc52518331f') { throw 'Unexpected desktop package.' }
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
