# Stage the exact frozen RC3 ZIP beside its verified LGPL source archives.
# Copies archives; it never rebuilds the EXE/ZIP or publishes anything.
param([switch]$VerifyOnly)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$dist = Join-Path $projectRoot 'dist'
$sourceRoot = Join-Path $dist 'source-offer-v0.5.0'
$handoffRoot = Join-Path $dist 'handoff-v0.5.0-rc3-20261025'
$appName = 'CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip'
$docsName = 'LGPL_SOURCE_DELIVERY_AND_REPLACEMENT.md'
$records = @(
    @{
        Name = $appName
        Source = Join-Path $dist $appName
        Sha256 = 'd221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757'
    },
    @{
        Name = 'source/qt-everywhere-src-6.12.0.tar.xz'
        Source = Join-Path $sourceRoot 'qt-everywhere-src-6.12.0.tar.xz'
        Sha256 = '98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165'
    },
    @{
        Name = 'source/pyside-setup-everywhere-src-6.12.0.tar.xz'
        Source = Join-Path $sourceRoot 'pyside-setup-everywhere-src-6.12.0.tar.xz'
        Sha256 = '099c1a597cf33c1b000e11cf68a0b82d216fb802bf81726efc720394f10c7751'
    }
)
$extras = @(
    @{
        Name = $appName + '.sha256'
        Source = Join-Path $dist ($appName + '.sha256')
    },
    @{
        Name = 'source/SHA256SUMS.txt'
        Source = Join-Path $sourceRoot 'SHA256SUMS.txt'
    },
    @{
        Name = $docsName
        Source = Join-Path $projectRoot ('docs/' + $docsName)
    },
    @{
        Name = 'DEPENDENCY_PROVENANCE_V050.md'
        Source = Join-Path $projectRoot 'docs/DEPENDENCY_PROVENANCE_V050.md'
    },
    @{
        Name = 'INDEPENDENT_QT_PYSIDE_REBUILD_RC3.md'
        Source = Join-Path $projectRoot 'docs/INDEPENDENT_QT_PYSIDE_REBUILD_RC3.md'
    },
    @{
        Name = 'RELEASE_CANDIDATE_REVIEW.md'
        Source = Join-Path $projectRoot 'docs/RELEASE_CANDIDATE_REVIEW.md'
    },
    @{
        Name = 'RELEASE_NOTES_DRAFT.md'
        Source = Join-Path $projectRoot 'docs/RELEASE_NOTES_DRAFT.md'
    }
)
$manifestName = 'HANDOFF_SHA256SUMS.txt'
$manifestContent = (($records | ForEach-Object { "$($_.Sha256)  $($_.Name)" }) -join "`n") + "`n"

function Assert-SourceFiles {
    foreach ($record in $records) {
        if (-not (Test-Path -LiteralPath $record.Source -PathType Leaf)) {
            throw "Missing handoff input: $($record.Source)"
        }
        $actual = (Get-FileHash -LiteralPath $record.Source -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actual -ne $record.Sha256) { throw "Handoff input hash mismatch: $($record.Source)" }
    }
    foreach ($extra in $extras) {
        if (-not (Test-Path -LiteralPath $extra.Source -PathType Leaf)) {
            throw "Missing handoff companion: $($extra.Source)"
        }
    }
    $sidecar = [System.IO.File]::ReadAllText($extras[0].Source).Trim()
    if ($sidecar -cne "$($records[0].Sha256)  $appName") { throw 'RC3 sidecar does not match RC3 ZIP' }
}

function Assert-Handoff {
    foreach ($record in $records) {
        $target = Join-Path $handoffRoot ($record.Name.Replace('/', [IO.Path]::DirectorySeparatorChar))
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { throw "Missing handoff file: $target" }
        $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actual -ne $record.Sha256) { throw "Handoff hash mismatch: $target" }
        Write-Output "VERIFIED $($record.Name) bytes=$((Get-Item -LiteralPath $target).Length)"
    }
    foreach ($extra in $extras) {
        $target = Join-Path $handoffRoot ($extra.Name.Replace('/', [IO.Path]::DirectorySeparatorChar))
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { throw "Missing handoff companion: $target" }
        $before = (Get-FileHash -LiteralPath $extra.Source -Algorithm SHA256).Hash
        $after = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
        if ($before -ne $after) { throw "Handoff companion differs: $($extra.Name)" }
    }
    $manifest = Join-Path $handoffRoot $manifestName
    if (-not (Test-Path -LiteralPath $manifest -PathType Leaf)) { throw 'Handoff checksum manifest missing' }
    $actualManifest = [System.IO.File]::ReadAllText($manifest)
    if ($actualManifest -cne $manifestContent) { throw 'Handoff checksum manifest differs' }
    Write-Output "HANDOFF_VERIFY_PASS $handoffRoot"
}

Assert-SourceFiles
if ($VerifyOnly) {
    Assert-Handoff
    exit 0
}
if (Test-Path -LiteralPath $handoffRoot) {
    throw "Refusing to overwrite an existing handoff; run -VerifyOnly: $handoffRoot"
}
[System.IO.Directory]::CreateDirectory($handoffRoot) | Out-Null
[System.IO.Directory]::CreateDirectory((Join-Path $handoffRoot 'source')) | Out-Null
foreach ($record in $records) {
    $target = Join-Path $handoffRoot ($record.Name.Replace('/', [IO.Path]::DirectorySeparatorChar))
    Copy-Item -LiteralPath $record.Source -Destination $target -ErrorAction Stop
}
foreach ($extra in $extras) {
    $target = Join-Path $handoffRoot ($extra.Name.Replace('/', [IO.Path]::DirectorySeparatorChar))
    Copy-Item -LiteralPath $extra.Source -Destination $target -ErrorAction Stop
}
[System.IO.File]::WriteAllText((Join-Path $handoffRoot $manifestName), $manifestContent,
    [System.Text.UTF8Encoding]::new($false))
Assert-Handoff
Write-Output 'INTERNAL_HANDOFF_STAGED_NO_REBUILD_NO_PUBLICATION'
