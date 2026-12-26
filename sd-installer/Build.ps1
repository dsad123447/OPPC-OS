param([Parameter(Mandatory=$true)][string]$UpdatePath, [Parameter(Mandatory=$true)][string]$ImagePath, [Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$firmware = (Resolve-Path -LiteralPath $ImagePath).Path
$dest = [IO.Path]::GetFullPath($OutputPath)
if ((Get-FileHash -LiteralPath $firmware -Algorithm SHA256).Hash -ne '6f174b38691edd1787f017cf4a47317e7f68c31c5a05e72a658bfc12863cee05') { throw 'Unexpected firmware.' }
$update = (Resolve-Path -LiteralPath $UpdatePath).Path
if ((Get-FileHash -LiteralPath $update).Hash -ne 'b37025330bdb6c777eb9dc662a21c727ce2487d2a49b95e6ceeb5f38633f9843') { throw 'Unexpected desktop package.' }
$cc = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$stub = Join-Path ([IO.Path]::GetDirectoryName($dest)) ('OPPC-' + [guid]::NewGuid().ToString('N') + '.exe')
Push-Location $PSScriptRoot
try {
    & $cc /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/out:$stub" "/resource:$update,oppc.deb" /reference:System.Management.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Image.cs Media.cs RawStream.cs Update.cs App.cs
    if ($LASTEXITCODE) { throw 'Compiler failed.' }
    $out = [IO.File]::Open($dest, 'CreateNew', 'Write', 'None')
    try {
        foreach ($path in @($stub, $firmware)) {
            $inputFile = [IO.File]::OpenRead($path)
            try { $inputFile.CopyTo($out, 1048576) } finally { $inputFile.Dispose() }
        }
        $out.Flush($true)
    } finally { $out.Dispose() }
} finally {
    Pop-Location
    if (Test-Path -LiteralPath $stub) { Remove-Item -LiteralPath $stub }
}
