# Build a portable directory; run on Windows with uv installed.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
uv sync --frozen
if ($LASTEXITCODE) { throw 'Runtime dependency installation failed' }
$root = (Get-Location).Path
uv run --with 'pyinstaller>=6.16,<7' --with 'Pillow>=10,<13' pyinstaller --noconfirm --clean --windowed --onedir --name CoordMaster --icon (Join-Path $root 'logos/export/logo-256.png') --version-file (Join-Path $root 'scripts/windows_version.txt') --specpath build --workpath build/pyinstaller --distpath dist --collect-data pyproj --paths $root main.py
if ($LASTEXITCODE) { throw 'PyInstaller build failed' }
Copy-Item LICENSE dist/CoordMaster/LICENSE.txt
Copy-Item README.md dist/CoordMaster/README.md
Copy-Item THIRD_PARTY_NOTICES.txt dist/CoordMaster/THIRD_PARTY_NOTICES.txt
Copy-Item README.zh-CN.md dist/CoordMaster/README.zh-CN.md
uv run python scripts/collect_licenses.py dist/CoordMaster/licenses
if ($LASTEXITCODE) { throw 'License collection failed' }
Compress-Archive -Path dist/CoordMaster -DestinationPath dist/CoordMaster-Windows-x64.zip -Force
Write-Output 'Portable app: dist/CoordMaster/CoordMaster.exe'
Write-Output 'Distribution: dist/CoordMaster-Windows-x64.zip'
