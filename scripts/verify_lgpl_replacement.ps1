# Independently built Qt/PySide replacement acceptance harness.
# No executable is run unless -RunGui is explicitly supplied.
# Original RC3 archive and original extracted app are never overwritten.
param(
    [Parameter(Mandatory = $true)][string]$ReplacementRoot,
    [switch]$RunGui,
    [switch]$KeepTestCopy
)

$ErrorActionPreference = 'Stop'
if ($KeepTestCopy -and -not $RunGui) { throw '-KeepTestCopy requires -RunGui' }
$root = Split-Path $PSScriptRoot -Parent
$archive = Join-Path $root 'dist/CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip'
$expectedArchiveHash = 'd221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757'
$candidate = (Resolve-Path -LiteralPath $ReplacementRoot -ErrorAction Stop).Path.TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $candidate -PathType Container)) { throw 'ReplacementRoot must be a directory' }
$provenance = Join-Path $candidate 'BUILD_PROVENANCE.txt'
if (-not (Test-Path -LiteralPath $provenance -PathType Leaf)) {
    throw 'Provide BUILD_PROVENANCE.txt with source revision, build commands, compiler and patches'
}
$hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($hash -ne $expectedArchiveHash) { throw 'Reference RC3 archive hash mismatch' }
$items = @(Get-ChildItem -LiteralPath $candidate -Recurse -File | Where-Object {
    $_.FullName -ne $provenance
})
if ($items.Count -eq 0) { throw 'Replacement directory contains no replacement libraries' }
$replacements = @()
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$reference = [System.IO.Compression.ZipFile]::OpenRead($archive)
try {
foreach ($file in $items) {
    $relative = $file.FullName.Substring($candidate.Length).TrimStart('\', '/') -replace '\\', '/'
    $permitted = $relative -match '^(Qt6(Core|Gui|Widgets|Network|Svg)\.dll|pyside6\.abi3\.dll|shiboken6\.abi3\.dll)$' -or
        $relative -match '^PySide6/(plugins/.+\.dll|.+\.pyd)$' -or
        $relative -match '^shiboken6/.+\.pyd$'
    if (-not $permitted) { throw "Unexpected replacement path: $relative" }
    # Always compare with the immutable RC3 ZIP, never mutable dist/CoordMaster.
    $entryName = 'CoordMaster/_internal/' + $relative
    $entry = $reference.GetEntry($entryName)
    if ($null -eq $entry) {
        # The Windows packaging ZIP records backslashes in entry names.
        $entry = $reference.GetEntry($entryName.Replace('/', '\'))
    }
    if ($null -eq $entry) {
        throw "Replacement has no corresponding entry in frozen RC3 ZIP: $relative"
    }
    $entryStream = $entry.Open()
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $before = [BitConverter]::ToString($sha.ComputeHash($entryStream)).Replace('-', '').ToLowerInvariant()
    } finally {
        $sha.Dispose()
        $entryStream.Dispose()
    }
    $after = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($before -eq $after) { throw "Unchanged same-hash copy is not a replacement test: $relative" }
    $replacements += @{ Relative = $relative; Source = $file.FullName; OldHash = $before; NewHash = $after }
    Write-Output "REPLACEMENT_CANDIDATE $relative old=$before new=$after"
}
} finally { $reference.Dispose() }
Write-Output "REPLACEMENT_HASH_AND_PATH_CHECK_PASS files=$($replacements.Count)"
Write-Output "BUILD_PROVENANCE_TO_REVIEW=$provenance"
if (-not $RunGui) {
    Write-Output 'CHECK_ONLY: no alternate libraries executed; no independent-build acceptance asserted'
    exit 0
}

$testRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('CoordMaster-LGPL-Swap-' + [guid]::NewGuid().ToString('N'))
$succeeded = $false
try {
    [System.IO.Directory]::CreateDirectory($testRoot) | Out-Null
    Expand-Archive -LiteralPath $archive -DestinationPath $testRoot -ErrorAction Stop
    $appRoot = Join-Path $testRoot 'CoordMaster'
    $exe = Join-Path $appRoot 'CoordMaster.exe'
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'RC3 archive did not extract the expected EXE' }
    foreach ($replacement in $replacements) {
        $target = Join-Path $appRoot ('_internal/' + $replacement.Relative)
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
            throw "Expected bundled file missing from extracted RC3: $($replacement.Relative)"
        }
        Copy-Item -LiteralPath $replacement.Source -Destination $target -Force
        $copied = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($copied -ne $replacement.NewHash) { throw "Copied replacement hash changed: $($replacement.Relative)" }
    }
    $uat = Join-Path $PSScriptRoot 'uat_windows_packaged.ps1'
    $assertBindings = @($replacements | Where-Object {
        $_.Relative -match '^(pyside6\.abi3\.dll|shiboken6\.abi3\.dll|PySide6/.+\.pyd|shiboken6/.+\.pyd)$'
    }).Count -gt 0
    foreach ($scenario in @('inspect', 'crs', 'batch')) {
        Write-Output "RUNNING_ISOLATED_REPLACEMENT_UAT=$scenario"
        & $uat -ExePath $exe -AssertQtModulePaths -AssertBindingModulePaths:$assertBindings -Scenario $scenario -Scale 1.0 -WindowWidth 960 -WindowHeight 900
        if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { throw "UAT exited nonzero for $scenario" }
    }
    $succeeded = $true
    Write-Output 'REPLACEMENT_ISOLATED_NATIVE_UAT_PASS; independently built origin still requires provenance review'
} finally {
    if ($KeepTestCopy) {
        Write-Output "ISOLATED_TEST_COPY_RETAINED=$testRoot"
    } elseif (Test-Path -LiteralPath $testRoot) {
        # This exact GUID-named tree was created by the harness for this run.
        Remove-Item -LiteralPath $testRoot -Recurse -Force
    }
}
if (-not $succeeded) { throw 'Replacement native acceptance did not complete' }
