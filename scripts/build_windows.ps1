# Build a portable directory; run on Windows with uv installed.
param(
    [string]$ArchiveName = 'CoordMaster-Windows-x64.zip'
)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$root = (Get-Location).Path
if ($ArchiveName -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]*\.zip$') {
    throw 'ArchiveName must be a ZIP filename, not a path'
}
$archivePath = Join-Path (Join-Path $root 'dist') $ArchiveName
$shaPath = "$archivePath.sha256"
if ((Test-Path -LiteralPath $archivePath) -or (Test-Path -LiteralPath $shaPath)) {
    throw "Release archive or checksum already exists; choose a new -ArchiveName: $ArchiveName"
}
$projectText = [System.IO.File]::ReadAllText((Join-Path $root 'pyproject.toml'))
$versionText = [System.IO.File]::ReadAllText((Join-Path $root 'scripts/windows_version.txt'))
$projectVersion = [regex]::Match($projectText, '(?m)^version\s*=\s*"([^"]+)"')
$resourceVersion = [regex]::Match($versionText, 'StringStruct\("FileVersion",\s*"([^"]+)"\)')
$productVersion = [regex]::Match($versionText, 'StringStruct\("ProductVersion",\s*"([^"]+)"\)')
if (-not $projectVersion.Success -or -not $resourceVersion.Success -or -not $productVersion.Success -or
    $projectVersion.Groups[1].Value -ne $resourceVersion.Groups[1].Value -or
    $projectVersion.Groups[1].Value -ne $productVersion.Groups[1].Value) {
    throw 'Python package version and Windows executable resource version must match'
}
$versionParts = $projectVersion.Groups[1].Value.Split('.')
$fixedVersions = [regex]::Matches($versionText, '(?:filevers|prodvers)=\(([^)]+)\)')
if ($versionParts.Count -ne 3 -or $fixedVersions.Count -ne 2) {
    throw 'Release version must have three numeric parts and both Windows fixed-version tuples'
}
$expectedFixed = ($versionParts + @('0')) -join ','
foreach ($fixed in $fixedVersions) {
    if (($fixed.Groups[1].Value -replace '\s', '') -ne $expectedFixed) {
        throw 'Windows fixed-version tuple differs from Python package version'
    }
}
$namedVersion = [regex]::Match($ArchiveName, '(?:^|[-_])v?(\d+\.\d+\.\d+)(?:[-_]|\.zip$)')
if ($namedVersion.Success -and $namedVersion.Groups[1].Value -ne $projectVersion.Groups[1].Value) {
    throw "Archive filename version differs from project version $($projectVersion.Groups[1].Value)"
}
uv sync --frozen
if ($LASTEXITCODE) { throw 'Runtime dependency installation failed' }
$managedPythonPrefix = (uv run --offline python -c 'import sys; print(sys.base_prefix)').Trim()
if ($LASTEXITCODE -or -not $managedPythonPrefix) { throw 'Cannot resolve managed Python runtime path' }
$managedDlls = Join-Path $managedPythonPrefix 'DLLs'
foreach ($library in @('libcrypto-3-x64.dll', 'libssl-3-x64.dll')) {
    if (-not (Test-Path -LiteralPath (Join-Path $managedDlls $library))) {
        throw "Managed Python runtime is missing $library"
    }
}
# PyInstaller otherwise may copy a same-named OpenSSL DLL from arbitrary tools
# earlier on PATH (observed with a Git distribution), changing release binaries.
$env:PATH = "$managedDlls;$env:PATH"
uv run --with 'pyinstaller>=6.16,<7' --with 'Pillow>=10,<13' pyinstaller --noconfirm --clean --windowed --onedir --name CoordMaster --icon (Join-Path $root 'logos/export/logo-256.png') --version-file (Join-Path $root 'scripts/windows_version.txt') --specpath build --workpath build/pyinstaller --distpath dist --collect-data pyproj --paths $root main.py
if ($LASTEXITCODE) { throw 'PyInstaller build failed' }
foreach ($library in @('libcrypto-3-x64.dll', 'libssl-3-x64.dll')) {
    $reference = Get-FileHash -LiteralPath (Join-Path $managedDlls $library) -Algorithm SHA256
    $bundled = Get-FileHash -LiteralPath (Join-Path $root "dist/CoordMaster/_internal/$library") -Algorithm SHA256
    if ($reference.Hash -ne $bundled.Hash) {
        throw "Unexpected $library origin: packaged DLL differs from the managed Python runtime"
    }
}
Copy-Item LICENSE dist/CoordMaster/LICENSE.txt
Copy-Item README.md dist/CoordMaster/README.md
Copy-Item THIRD_PARTY_NOTICES.txt dist/CoordMaster/THIRD_PARTY_NOTICES.txt
Copy-Item README.zh-CN.md dist/CoordMaster/README.zh-CN.md
uv run python scripts/collect_licenses.py dist/CoordMaster/licenses
if ($LASTEXITCODE) { throw 'License collection failed' }
# A fresh build can race with antivirus/indexing software briefly scanning newly
# copied Qt attribution files. Keep partial ZIPs away from the final name, and
# retry transient sharing violations without touching an existing release ZIP.
$temporaryArchives = @()
$archiveCreated = $false
try {
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        $temporaryArchive = Join-Path (Join-Path $root 'dist') ('.coordmaster-build-' + [guid]::NewGuid().ToString('N') + '.zip')
        $temporaryArchives += $temporaryArchive
        try {
            Compress-Archive -Path dist/CoordMaster -DestinationPath $temporaryArchive -ErrorAction Stop
            if ((Test-Path -LiteralPath $archivePath) -or (Test-Path -LiteralPath $shaPath)) {
                throw "Release archive or checksum was created during the build: $ArchiveName"
            }
            Move-Item -LiteralPath $temporaryArchive -Destination $archivePath -ErrorAction Stop
            $archiveCreated = $true
            break
        } catch {
            if ($attempt -eq 3 -or (Test-Path -LiteralPath $archivePath) -or (Test-Path -LiteralPath $shaPath)) {
                throw
            }
            Start-Sleep -Seconds $attempt
        }
    }
} finally {
    foreach ($temporaryArchive in $temporaryArchives) {
        if (Test-Path -LiteralPath $temporaryArchive) {
            Remove-Item -LiteralPath $temporaryArchive -Force -ErrorAction SilentlyContinue
        }
    }
}
if (-not $archiveCreated) { throw 'Windows ZIP build did not produce an archive' }
$digest = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
$shaLine = '{0}  {1}' -f $digest, $ArchiveName
[System.IO.File]::WriteAllText($shaPath, $shaLine + [Environment]::NewLine, [System.Text.Encoding]::ASCII)
Write-Output 'Portable app: dist/CoordMaster/CoordMaster.exe'
Write-Output "Distribution: $archivePath"
Write-Output "SHA-256: $digest"
