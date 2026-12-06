param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
Push-Location $root
try {
    & $Python -m PyInstaller --noconfirm --onedir --windowed --noupx --name GeometricModeler --add-data 'docs/presets.json:docs' main.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

    $bundle = Join-Path $root 'dist/GeometricModeler'
    Copy-Item 'PACKAGING.md' -Destination $bundle
    $archive = Join-Path $root 'dist/GeometricModeler-Windows-x64.zip'
    Compress-Archive -LiteralPath $bundle -DestinationPath $archive -Force
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash.ToLowerInvariant()
    "$hash *GeometricModeler-Windows-x64.zip" | Set-Content 'dist/SHA256SUMS.txt' -Encoding ascii
    Get-Content 'dist/SHA256SUMS.txt'
} finally { Pop-Location }
