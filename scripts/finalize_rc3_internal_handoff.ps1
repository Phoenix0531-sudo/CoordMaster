# Add independent rebuild evidence and refreshed documents to the already
# staged RC3 handoff. Never rebuild or overwrite the immutable application
# archive, sources or checksum sidecar.
param([switch]$VerifyOnly)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$dist = Join-Path $projectRoot 'dist'
$handoff = Join-Path $dist 'handoff-v0.5.0-rc3-20261025'
$candidate = Join-Path $dist 'lgpl-rebuild-v0.5.0/qt-pyside-candidate'
$logSource = Join-Path $dist 'lgpl-rebuild-v0.5.0/REPLACEMENT_GUI_UAT_20261025.log'
$proof = Join-Path $handoff 'replacement-proof/qt-pyside-candidate'
$logTarget = Join-Path $handoff 'replacement-proof/NATIVE_GUI_UAT_LOG.txt'
$manifestPath = Join-Path $handoff 'replacement-proof/SHA256SUMS.txt'

$immutable = @(
    @{ Name = 'CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip'; Sha = 'd221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757' },
    @{ Name = 'source/qt-everywhere-src-6.12.0.tar.xz'; Sha = '98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165' },
    @{ Name = 'source/pyside-setup-everywhere-src-6.12.0.tar.xz'; Sha = '099c1a597cf33c1b000e11cf68a0b82d216fb802bf81726efc720394f10c7751' }
)
$candidates = [ordered]@{
    'Qt6Core.dll' = 'c71a86491bb20b42d6d9a50ea2283c0559b932507bf2c7d32430e0234a3a51e3'
    'Qt6Gui.dll' = '25080235edfd41fe04476ec5e6edafef1386e9b2085bcdd81895660a12327005'
    'Qt6Network.dll' = 'da6d9e35ccd0e69aa3a42233dcdaf7b2b926b791f2b272651776a50d9962fc82'
    'Qt6Widgets.dll' = '9c9233df378a4dea34fcf387024d8dac7c58450fb72db780575527275fdcd6ca'
    'PySide6/plugins/platforms/qwindows.dll' = 'fdcacd78ab8919eec98dcbf506acd2d933e2987bfcfa2fb8b2be810164541c36'
    'pyside6.abi3.dll' = '36a1fe7e9dbec9280ecde370f7f56b0742c212129ff9d539cdb8baf2be3bd158'
    'shiboken6.abi3.dll' = 'c0828fbcb5c7493ff95977c40adbdfea2ef5904e3af418c46c1269a33312664a'
    'PySide6/QtCore.pyd' = '456ffb0c862a0ed4138d6e9595cf539c5301b1d50020a5d73cfd620965aecb9c'
    'PySide6/QtGui.pyd' = '6c9f6de9edab9de1f34fab65e82447bdb9c88d4b0d99b8d2c9ea7e14a933bb93'
    'PySide6/QtWidgets.pyd' = '0c516a9914638b7f17b346dca94f8256c9200065405211ac1a1a3a04bcfbe58b'
    'shiboken6/Shiboken.pyd' = '60ce1e4b86ced0dbb275d8d95a92e17a2c4f3786ed9779a0c0d128bdadedb775'
}
$documents = @(
    'LGPL_SOURCE_DELIVERY_AND_REPLACEMENT.md',
    'DEPENDENCY_PROVENANCE_V050.md',
    'INDEPENDENT_QT_PYSIDE_REBUILD_RC3.md',
    'RELEASE_CANDIDATE_REVIEW.md'
)

function Assert-Hash([string]$path, [string]$expected) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Missing required handoff item: $path"
    }
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -cne $expected) { throw "SHA-256 mismatch: $path expected=$expected got=$actual" }
}

# Validate original immutable inputs BEFORE touching the handoff companions.
foreach ($item in $immutable) {
    $path = Join-Path $handoff $item.Name
    Assert-Hash $path $item.Sha
    Write-Output "FROZEN_HANDOFF_ARCHIVE_VERIFIED $($item.Name)"
}
foreach ($name in $candidates.Keys) {
    Assert-Hash (Join-Path $candidate $name) $candidates[$name]
}
$buildRecord = Join-Path $candidate 'BUILD_PROVENANCE.txt'
if (-not (Test-Path -LiteralPath $buildRecord -PathType Leaf)) {
    throw 'Independent candidate lacks BUILD_PROVENANCE.txt'
}
foreach ($name in $documents) {
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot ('docs/' + $name)) -PathType Leaf)) {
        throw "Source documentation missing: $name"
    }
}

$recordSha = (Get-FileHash -LiteralPath $buildRecord -Algorithm SHA256).Hash.ToLowerInvariant()
if (-not (Test-Path -LiteralPath $logSource -PathType Leaf)) {
    throw 'Missing final native Windows replacement log'
}
$testLog = Get-Content -LiteralPath $logSource -Raw
if ($testLog -notmatch 'REPLACEMENT_HASH_AND_PATH_CHECK_PASS files=11' -or
    $testLog -notmatch 'REPLACEMENT_ISOLATED_NATIVE_UAT_PASS' -or
    @([regex]::Matches($testLog, 'PACKAGED_BINDING_MODULE_PATHS_ISOLATED_PASS')).Count -ne 3) {
    throw 'Replacement evidence log lacks required checks'
}
$logSha = (Get-FileHash -LiteralPath $logSource -Algorithm SHA256).Hash.ToLowerInvariant()
$lines = @($candidates.Keys | ForEach-Object { "$($candidates[$_])  qt-pyside-candidate/$_" })
$lines += "$recordSha  qt-pyside-candidate/BUILD_PROVENANCE.txt"
$oldManifest = ($lines -join [Environment]::NewLine) + [Environment]::NewLine
$lines += "$logSha  NATIVE_GUI_UAT_LOG.txt"
$manifest = ($lines -join [Environment]::NewLine) + [Environment]::NewLine

if (-not $VerifyOnly) {
    foreach ($name in $documents) {
        $source = Join-Path $projectRoot ('docs/' + $name)
        Copy-Item -LiteralPath $source -Destination (Join-Path $handoff $name) -Force
    }
    [System.IO.Directory]::CreateDirectory($proof) | Out-Null
    foreach ($name in $candidates.Keys) {
        $dest = Join-Path $proof $name
        [System.IO.Directory]::CreateDirectory((Split-Path $dest)) | Out-Null
        if (Test-Path -LiteralPath $dest -PathType Leaf) {
            Assert-Hash $dest $candidates[$name]
        } else {
            Copy-Item -LiteralPath (Join-Path $candidate $name) -Destination $dest
        }
    }
    $destRecord = Join-Path $proof 'BUILD_PROVENANCE.txt'
    if (Test-Path -LiteralPath $destRecord -PathType Leaf) {
        Assert-Hash $destRecord $recordSha
    } else {
        Copy-Item -LiteralPath $buildRecord -Destination $destRecord
    }
    if (Test-Path -LiteralPath $logTarget -PathType Leaf) {
        Assert-Hash $logTarget $logSha
    } else {
        Copy-Item -LiteralPath $logSource -Destination $logTarget
    }
    if (Test-Path -LiteralPath $manifestPath -PathType Leaf) {
        $existing = [System.IO.File]::ReadAllText($manifestPath)
        if ($existing -cne $manifest -and $existing -cne $oldManifest) {
            throw 'Refusing to overwrite divergent replacement checksum manifest'
        }
        if ($existing -cne $manifest) {
            [System.IO.File]::WriteAllText($manifestPath, $manifest, [System.Text.UTF8Encoding]::new($false))
        }
    } else {
        [System.IO.File]::WriteAllText($manifestPath, $manifest, [System.Text.UTF8Encoding]::new($false))
    }
}

foreach ($name in $documents) {
    $source = Join-Path $projectRoot ('docs/' + $name)
    $copy = Join-Path $handoff $name
    Assert-Hash $copy ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant())
}
foreach ($name in $candidates.Keys) {
    Assert-Hash (Join-Path $proof $name) $candidates[$name]
}
Assert-Hash (Join-Path $proof 'BUILD_PROVENANCE.txt') $recordSha
Assert-Hash $logTarget $logSha
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf) -or
    [System.IO.File]::ReadAllText($manifestPath) -cne $manifest) {
    throw 'Replacement checksum manifest missing or invalid'
}

& (Join-Path $PSScriptRoot 'stage_release_handoff.ps1') -VerifyOnly
if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { throw 'Base handoff verification failed' }
Write-Output "INTERNAL_RC3_FINAL_HANDOFF_PASS candidate_files=$($candidates.Count) no_archive_rebuild=TRUE"
