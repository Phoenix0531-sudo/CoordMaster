# Capture only the packaged CoordMaster window, without capturing the desktop.
# Output defaults to an ignored dist/ evidence folder; no user settings change.
param(
    [int]$WindowWidth = 960,
    [int]$WindowHeight = 900,
    [ValidateRange(1.0, 2.0)]
    [double]$Scale = 1.0,
    [string]$Output = ''
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
[StructLayout(LayoutKind.Sequential)]
public struct CoordScreenshotRect { public int Left; public int Top; public int Right; public int Bottom; }
public static class CoordScreenshotNative {
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr hwnd, int x, int y, int width, int height, bool repaint);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out CoordScreenshotRect rect);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
}
'@

$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root 'dist/CoordMaster/CoordMaster.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Missing packaged EXE: $exe" }
if (-not $Output) {
    $Output = Join-Path $root ("dist/uat-evidence-v0.5.0/CoordMaster-" + $WindowWidth + "x" + $WindowHeight + "-qt" + $Scale + ".png")
}
$destination = [System.IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $destination) {
    throw "Refusing to overwrite an existing native screenshot: $destination"
}
$directory = Split-Path $destination -Parent
[System.IO.Directory]::CreateDirectory($directory) | Out-Null
$config = Join-Path ([System.IO.Path]::GetTempPath()) ("CoordMaster-Capture-" + [guid]::NewGuid().ToString('N'))
[System.IO.Directory]::CreateDirectory($config) | Out-Null
$oldConfig = $env:COORDMASTER_CONFIG_DIR
$oldScale = $env:QT_SCALE_FACTOR
$process = $null
try {
    try {
        $env:COORDMASTER_CONFIG_DIR = $config
        $env:QT_SCALE_FACTOR = $Scale.ToString([System.Globalization.CultureInfo]::InvariantCulture)
        $process = Start-Process -FilePath $exe -PassThru
    } finally {
        $env:COORDMASTER_CONFIG_DIR = $oldConfig
        $env:QT_SCALE_FACTOR = $oldScale
    }
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 250
        $process.Refresh()
        if ($process.MainWindowHandle -ne [IntPtr]::Zero -or $process.HasExited) { break }
    }
    if ($process.HasExited -or $process.MainWindowHandle -eq [IntPtr]::Zero) {
        throw 'Packaged application did not open a capture window'
    }
    $window = $process.MainWindowHandle
    if (-not [CoordScreenshotNative]::MoveWindow($window, 20, 20, $WindowWidth, $WindowHeight, $true)) {
        throw 'Failed to resize packaged application window'
    }
    Start-Sleep -Milliseconds 600
    $bounds = New-Object CoordScreenshotRect
    if (-not [CoordScreenshotNative]::GetWindowRect($window, [ref]$bounds)) {
        throw 'Failed to read packaged application bounds'
    }
    $width = $bounds.Right - $bounds.Left
    $height = $bounds.Bottom - $bounds.Top
    $bitmap = New-Object System.Drawing.Bitmap($width, $height)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    try {
        $hdc = $graphics.GetHdc()
        try {
            if (-not [CoordScreenshotNative]::PrintWindow($window, $hdc, [uint32]2)) {
                throw 'PrintWindow could not render the target application'
            }
        } finally {
            $graphics.ReleaseHdc($hdc)
        }
        $bitmap.Save($destination, [System.Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }
    Write-Output "PACKAGED_WINDOW_CAPTURE_PASS path=$destination window=${width}x${height} qt_scale=$Scale"
} finally {
    if ($null -ne $process) {
        $process.Refresh()
        if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force }
    }
    if ([System.IO.Directory]::Exists($config)) { [System.IO.Directory]::Delete($config, $true) }
}
