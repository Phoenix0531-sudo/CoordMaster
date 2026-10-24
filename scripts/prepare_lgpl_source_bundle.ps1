# Acquire distributor-held source archives separately from the portable EXE.
# These pinned upstream sources are necessary inputs to a corresponding-source
# review, not an assertion that a binary distribution is already LGPL-compliant.
param(
    [string]$Destination = '',
    [switch]$VerifyOnly
)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$root = (Get-Location).Path
if (-not $Destination) {
    $Destination = Join-Path $root 'dist/source-offer-v0.5.0'
}
$sources = @(
    @{
        File = 'qt-everywhere-src-6.12.0.tar.xz'
        Url = 'https://download.qt.io/official_releases/qt/6.12/6.12.0/single/qt-everywhere-src-6.12.0.tar.xz'
        Size = [long]443394020
        Sha256 = '98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165'
    },
    @{
        File = 'pyside-setup-everywhere-src-6.12.0.tar.xz'
        Url = 'https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.0-src/pyside-setup-everywhere-src-6.12.0.tar.xz'
        Size = [long]18211772
        Sha256 = '099c1a597cf33c1b000e11cf68a0b82d216fb802bf81726efc720394f10c7751'
    }
)
if (-not (Test-Path -LiteralPath $Destination -PathType Container)) {
    if ($VerifyOnly) { throw "Source directory does not exist: $Destination" }
    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
}

$manifestLines = @()
foreach ($source in $sources) {
    $destinationFile = Join-Path $Destination $source.File
    if (-not (Test-Path -LiteralPath $destinationFile -PathType Leaf)) {
        if ($VerifyOnly) { throw "Required source is not staged: $destinationFile" }
        $partialFile = Join-Path $Destination ('.' + $source.File + '.' + [guid]::NewGuid().ToString('N') + '.partial')
        try {
            Write-Output "Downloading $($source.File) from $($source.Url)"
            Invoke-WebRequest -UseBasicParsing -Uri $source.Url -OutFile $partialFile -TimeoutSec 1800
            $partialInfo = Get-Item -LiteralPath $partialFile
            $partialHash = (Get-FileHash -LiteralPath $partialFile -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($partialInfo.Length -ne $source.Size -or $partialHash -ne $source.Sha256) {
                throw "Source size or SHA-256 mismatch: $($source.File)"
            }
            if (Test-Path -LiteralPath $destinationFile) {
                throw "Refusing to overwrite a source archive: $destinationFile"
            }
            Move-Item -LiteralPath $partialFile -Destination $destinationFile
        } finally {
            if (Test-Path -LiteralPath $partialFile) {
                Remove-Item -LiteralPath $partialFile -Force
            }
        }
    }
    $info = Get-Item -LiteralPath $destinationFile
    $digest = (Get-FileHash -LiteralPath $destinationFile -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($info.Length -ne $source.Size -or $digest -ne $source.Sha256) {
        throw "Staged source differs from the official recorded archive: $($source.File)"
    }
    $manifestLines += "$digest  $($source.File)"
    Write-Output "VERIFIED: $($source.File) ($($info.Length) bytes)"
}
$manifest = Join-Path $Destination 'SHA256SUMS.txt'
$manifestText = ($manifestLines -join [Environment]::NewLine) + [Environment]::NewLine
if (Test-Path -LiteralPath $manifest) {
    if ([System.IO.File]::ReadAllText($manifest) -ne $manifestText) {
        throw "Existing source checksum manifest differs: $manifest"
    }
} elseif (-not $VerifyOnly) {
    [System.IO.File]::WriteAllText($manifest, $manifestText, [System.Text.Encoding]::ASCII)
} else {
    throw "Source checksum manifest is absent: $manifest"
}
Write-Output "SOURCE_BUNDLE_VERIFIED: $Destination"
