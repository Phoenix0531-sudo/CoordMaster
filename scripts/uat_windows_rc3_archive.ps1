# Run the two remaining native GUI regressions from an extracted, hash-pinned
# copy of the *actual RC3 ZIP*, not from the mutable dist/CoordMaster staging.
param([switch]$KeepExtracted)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$archive = Join-Path $root 'dist/CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip'
$expected = 'd221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757'
$actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw 'Actual RC3 ZIP SHA-256 differs from approved internal candidate' }
$extract = Join-Path ([IO.Path]::GetTempPath()) ('CoordMaster-RC3-UAT-' + [guid]::NewGuid().ToString('N'))
try {
    [IO.Directory]::CreateDirectory($extract) | Out-Null
    Expand-Archive -LiteralPath $archive -DestinationPath $extract -ErrorAction Stop
    $exe = Join-Path $extract 'CoordMaster/CoordMaster.exe'
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Extracted RC3 executable missing' }
    $configDir = Join-Path $extract 'UATConfig'
    foreach ($scenario in @('batch_cancel', 'datum_save', 'datum_reopen')) {
        Write-Output "ACTUAL_RC3_ARCHIVE_NATIVE_SCENARIO=$scenario"
        & (Join-Path $PSScriptRoot 'uat_windows_packaged.ps1') -ExePath $exe `
            -ConfigDirectory $configDir -AssertQtModulePaths -Scenario $scenario `
            -Scale 1.0 -WindowWidth 960 -WindowHeight 900
        if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { throw "Actual RC3 GUI test exited nonzero: $scenario" }
    }
    Write-Output 'ACTUAL_RC3_ZIP_BATCH_CANCEL_HELMERT_SAVE_AND_RESTART_READBACK_PASS; ARCHIVE_UNCHANGED'
} finally {
    if ($KeepExtracted) {
        Write-Output "EXTRACTED_RC3_TEST_COPY_RETAINED=$extract"
    } elseif (Test-Path -LiteralPath $extract) {
        Remove-Item -LiteralPath $extract -Recurse -Force
    }
}
