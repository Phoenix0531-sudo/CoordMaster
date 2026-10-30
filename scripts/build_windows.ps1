# Build a portable directory; run on Windows with uv installed.
param(
    [string]$ArchiveName = 'CoordMaster-Windows-x64.zip',
    [string]$IsolatedBuildDirectory = ''
)

$ErrorActionPreference = 'Stop'
function Get-Sha256([string]$Path) {
    $stream = [System.IO.File]::OpenRead($Path)
    $algorithm = [System.Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($algorithm.ComputeHash($stream)) -replace '-', '').ToLowerInvariant()
    } finally {
        $algorithm.Dispose()
        $stream.Dispose()
    }
}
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
$buildRoot = Join-Path $root 'build'
$distPath = Join-Path $root 'dist'
$workPath = Join-Path $buildRoot 'pyinstaller'
$specPath = $buildRoot
if ($IsolatedBuildDirectory) {
    # Only a fresh, single directory directly under the existing build directory.
    # Reject links at the parent so an apparently safe path cannot escape.
    if ($IsolatedBuildDirectory -notmatch '^build[\\/][A-Za-z0-9][A-Za-z0-9_-]*$') {
        throw 'IsolatedBuildDirectory must be a new build/<name> directory'
    }
    $buildInfo = Get-Item -LiteralPath $buildRoot -Force
    if ($buildInfo.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'The build directory must not be a reparse point'
    }
    $isolated = Join-Path $buildRoot ($IsolatedBuildDirectory -replace '^build[\\/]', '')
    if (Test-Path -LiteralPath $isolated) { throw "Isolated build directory already exists: $isolated" }
    New-Item -ItemType Directory -Path $isolated -ErrorAction Stop | Out-Null
    $distPath = Join-Path $isolated 'dist'
    $workPath = Join-Path $isolated 'work'
    $specPath = Join-Path $isolated 'spec'
    New-Item -ItemType Directory -Path $specPath -ErrorAction Stop | Out-Null
}
$appPath = Join-Path $distPath 'CoordMaster'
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
$cleanArgs = if ($IsolatedBuildDirectory) { @() } else { @('--clean') }
uv run --with 'pyinstaller>=6.16,<7' --with 'Pillow>=10,<13' pyinstaller --noconfirm @cleanArgs --windowed --onedir --name CoordMaster --icon (Join-Path $root 'logos/export/logo-256.png') --version-file (Join-Path $root 'scripts/windows_version.txt') --specpath $specPath --workpath $workPath --distpath $distPath --collect-data pyproj --paths $root main.py
if ($LASTEXITCODE) { throw 'PyInstaller build failed' }
foreach ($library in @('libcrypto-3-x64.dll', 'libssl-3-x64.dll')) {
    $reference = Get-Sha256 (Join-Path $managedDlls $library)
    $bundled = Get-Sha256 (Join-Path $appPath "_internal/$library")
    if ($reference -ne $bundled) {
        throw "Unexpected $library origin: packaged DLL differs from the managed Python runtime"
    }
}
Copy-Item LICENSE (Join-Path $appPath 'LICENSE.txt')
Copy-Item README.md (Join-Path $appPath 'README.md')
Copy-Item THIRD_PARTY_NOTICES.txt (Join-Path $appPath 'THIRD_PARTY_NOTICES.txt')
Copy-Item README.zh-CN.md (Join-Path $appPath 'README.zh-CN.md')
uv run python scripts/collect_licenses.py (Join-Path $appPath 'licenses')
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
            Compress-Archive -Path $appPath -DestinationPath $temporaryArchive -ErrorAction Stop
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
$digest = Get-Sha256 $archivePath
$shaLine = '{0}  {1}' -f $digest, $ArchiveName
[System.IO.File]::WriteAllText($shaPath, $shaLine + [Environment]::NewLine, [System.Text.Encoding]::ASCII)
Write-Output "Portable app: $(Join-Path $appPath 'CoordMaster.exe')"
Write-Output "Distribution: $archivePath"
Write-Output "SHA-256: $digest"
