# Native UI smoke-test helper for an isolated copy of the frozen Windows app.
# Posts mouse messages only to the test process; never moves the global cursor.
param(
    [ValidateSet('inspect', 'crs', 'batch', 'batch_invalid', 'settings', 'projection', 'datum')]
    [string]$Scenario = 'inspect',
    [ValidateRange(1.0, 2.0)]
    [double]$Scale = 1.0,
    [int]$WindowWidth = 0,
    [int]$WindowHeight = 0
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

[StructLayout(LayoutKind.Sequential)]
public struct CoordTestPoint { public int X; public int Y; }
[StructLayout(LayoutKind.Sequential)]
public struct CoordTestRect { public int Left; public int Top; public int Right; public int Bottom; }

public static class CoordTestNative {
    public delegate bool EnumProc(IntPtr window, IntPtr argument);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc callback, IntPtr argument);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr window, out uint processId);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr window, ref CoordTestPoint point);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr window, uint message, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr window, out CoordTestRect rect);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr window, int x, int y, int width, int height, bool repaint);
    public static IntPtr[] VisibleWindows(uint pid) {
        var result = new List<IntPtr>();
        EnumWindows((window, argument) => {
            uint owner;
            GetWindowThreadProcessId(window, out owner);
            if (owner == pid && IsWindowVisible(window)) result.Add(window);
            return true;
        }, IntPtr.Zero);
        return result.ToArray();
    }
    public static IntPtr WindowAtPoint(uint processId, int x, int y) {
        IntPtr selected = IntPtr.Zero;
        long smallest = long.MaxValue;
        foreach (var window in VisibleWindows(processId)) {
            CoordTestRect rect;
            if (!GetWindowRect(window, out rect)) continue;
            if (x < rect.Left || x >= rect.Right || y < rect.Top || y >= rect.Bottom) continue;
            long area = (long)(rect.Right - rect.Left) * (rect.Bottom - rect.Top);
            if (area < smallest) { selected = window; smallest = area; }
        }
        return selected;
    }
}
'@

function Get-Buttons($window) {
    $root = [System.Windows.Automation.AutomationElement]::FromHandle($window)
    $nodes = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    $buttons = @()
    foreach ($element in $nodes) {
        if ($element.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button) {
            $buttons += $element
        }
    }
    return $buttons
}

function Click-OwnWindowButton($window, $button) {
    $box = $button.Current.BoundingRectangle
    if ($box.IsEmpty) { throw "Cannot click a button without an accessible bounding rectangle" }
    $point = New-Object CoordTestPoint
    $point.X = [int]($box.X + $box.Width / 2)
    $point.Y = [int]($box.Y + $box.Height / 2)
    if (-not [CoordTestNative]::ScreenToClient($window, [ref]$point)) {
        throw "ScreenToClient failed for owned app window"
    }
    $position = [IntPtr]::new((($point.Y -band 65535) -shl 16) -bor ($point.X -band 65535))
    foreach ($event in @(0x0200, 0x0201, 0x0202)) {
        $state = if ($event -eq 0x0201) { [IntPtr]::new(1) } else { [IntPtr]::Zero }
        if (-not [CoordTestNative]::PostMessage($window, [uint32]$event, $state, $position)) {
            throw "PostMessage failed for owned app window"
        }
    }
}

function Click-OwnProcessElement($processId, $element) {
    $rect = $element.Current.BoundingRectangle
    $screenX = [int]($rect.X + $rect.Width / 2)
    $screenY = [int]($rect.Y + $rect.Height / 2)
    $window = [CoordTestNative]::WindowAtPoint([uint32]$processId, $screenX, $screenY)
    if ($window -eq [IntPtr]::Zero) {
        throw "No visible test-process window covers requested element"
    }
    Click-OwnWindowButton $window $element
}

$projectRoot = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $projectRoot 'dist/CoordMaster/CoordMaster.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Executable not found: $exe" }
$tempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("CoordMaster-Native-UAT-" + [guid]::NewGuid().ToString('N'))
[System.IO.Directory]::CreateDirectory($tempDir) | Out-Null
$oldConfig = $env:COORDMASTER_CONFIG_DIR
$oldScale = $env:QT_SCALE_FACTOR
$env:COORDMASTER_CONFIG_DIR = $tempDir
$env:QT_SCALE_FACTOR = $Scale.ToString([System.Globalization.CultureInfo]::InvariantCulture)
$process = Start-Process -FilePath $exe -PassThru
$env:COORDMASTER_CONFIG_DIR = $oldConfig
$env:QT_SCALE_FACTOR = $oldScale
try {
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        Start-Sleep -Milliseconds 250
        $process.Refresh()
        if ($process.MainWindowHandle -ne [IntPtr]::Zero -or $process.HasExited) { break }
    }
    if ($process.MainWindowHandle -eq [IntPtr]::Zero) { throw "Frozen app did not open a main window" }
    $mainWindow = $process.MainWindowHandle
    if ($WindowWidth -gt 0 -and $WindowHeight -gt 0) {
        if (-not [CoordTestNative]::MoveWindow($mainWindow, 20, 20, $WindowWidth, $WindowHeight, $true)) {
            throw "Could not resize the isolated packaged test window"
        }
        Start-Sleep -Milliseconds 350
    }
    $buttons = @(Get-Buttons $mainWindow)
    Write-Output "PACKAGED_NATIVE_WINDOW pid=$($process.Id) hwnd=$mainWindow scenario=$Scenario qt_scale=$Scale"
    foreach ($button in $buttons) { Write-Output ("BUTTON: " + $button.Current.Name.Replace("`n", " / ")) }
    $windowBounds = [System.Windows.Automation.AutomationElement]::FromHandle($mainWindow).Current.BoundingRectangle
    # In compact layouts Qt uses the shorter visible text "批量" for this action.
    $required = @('设置', '批量', '转换', '复制结果')
    foreach ($label in $required) {
        $button = @($buttons | Where-Object {
            $_.Current.Name -eq $label -or ($label -eq '批量' -and $_.Current.Name -eq '批量转换')
        }) | Select-Object -First 1
        if (-not $button) { throw "Required packaged navigation/action button missing: $label" }
        $bounds = $button.Current.BoundingRectangle
        $contained = ($bounds.Left -ge $windowBounds.Left - 2 -and
            $bounds.Right -le $windowBounds.Right + 2 -and
            $bounds.Top -ge $windowBounds.Top - 2 -and
            $bounds.Bottom -le $windowBounds.Bottom + 2)
        if (-not $contained) { throw "Required packaged button outside native window: $label" }
    }
    Write-Output "PACKAGED_ACTION_NAVIGATION_BOUNDS_PASS"

    if ($Scenario -ne 'inspect') {
        $pattern = switch ($Scenario) {
            'crs' { 'EPSG:4326' }
            'batch' { '批量' }
            'batch_invalid' { '批量' }
            'settings' { '设置' }
            'projection' { '设置' }
            'datum' { '设置' }
        }
        $choice = $buttons | Where-Object { $_.Current.Name -like "*$pattern*" } | Select-Object -First 1
        if (-not $choice) { throw "Cannot find the $Scenario button" }
        Click-OwnWindowButton $mainWindow $choice
        $dialogWindows = @()
        for ($attempt = 0; $attempt -lt 40; $attempt++) {
            Start-Sleep -Milliseconds 250
            $dialogWindows = @([CoordTestNative]::VisibleWindows([uint32]$process.Id) |
                Where-Object { $_ -ne $mainWindow })
            if ($dialogWindows.Count -gt 0) { break }
        }
        Write-Output "OWNED_DIALOG_WINDOWS=$($dialogWindows.Count)"
        foreach ($dialog in $dialogWindows) {
            $uiRoot = [System.Windows.Automation.AutomationElement]::FromHandle($dialog)
            Write-Output "DIALOG: $($uiRoot.Current.Name) HWND=$dialog"
            $dialogButtons = @(Get-Buttons $dialog)
            foreach ($button in $dialogButtons) {
                Write-Output ("DIALOG_BUTTON: " + $button.Current.Name.Replace("`n", " / "))
            }
            $controls = $uiRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                [System.Windows.Automation.Condition]::TrueCondition)
            foreach ($control in $controls) {
                $typeName = $control.Current.ControlType.ProgrammaticName
                if ($typeName -match 'Edit|ComboBox|CheckBox|Table|List') {
                    Write-Output "DIALOG_CONTROL: $typeName :: $($control.Current.Name)"
                    if ($typeName -eq 'ControlType.ComboBox') {
                        $patterns = @($control.GetSupportedPatterns() | ForEach-Object { $_.ProgrammaticName })
                        Write-Output ('DIALOG_PATTERNS: ' + ($patterns -join ', '))
                    }
                }
            }
        }
        if ($dialogWindows.Count -eq 0) { throw "No native modal/window followed $Scenario button click" }

        $dialogWindow = $dialogWindows[0]
        $dialogRoot = [System.Windows.Automation.AutomationElement]::FromHandle($dialogWindow)
        $allControls = $dialogRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition)
        if ($Scenario -in @('projection', 'datum')) {
            $subDialogButtonName = if ($Scenario -eq 'projection') { '投影参数' } else { '基准转换参数' }
            $openSubDialog = @(Get-Buttons $dialogWindow | Where-Object {
                $_.Current.Name -like "*$subDialogButtonName*"
            }) | Select-Object -First 1
            if (-not $openSubDialog) { throw "Cannot locate packaged $Scenario settings entry" }
            Click-OwnWindowButton $dialogWindow $openSubDialog
            $newWindows = @()
            for ($attempt = 0; $attempt -lt 40; $attempt++) {
                Start-Sleep -Milliseconds 250
                $newWindows = @([CoordTestNative]::VisibleWindows([uint32]$process.Id) |
                    Where-Object { $_ -ne $mainWindow -and $_ -ne $dialogWindow })
                if ($newWindows.Count -gt 0) { break }
            }
            if ($newWindows.Count -ne 1) { throw "Expected one packaged $Scenario subdialog" }
            $subWindow = $newWindows[0]
            $subRoot = [System.Windows.Automation.AutomationElement]::FromHandle($subWindow)
            Write-Output "SETTINGS_SUBDIALOG=$($subRoot.Current.Name)"
            $subButtons = @(Get-Buttons $subWindow)
            foreach ($subButton in $subButtons) {
                Write-Output "SUBDIALOG_BUTTON=$($subButton.Current.Name)"
            }
            if ($Scenario -eq 'projection') {
                $apply = @($subButtons | Where-Object { $_.Current.Name -like '*应用并关闭*' }) |
                    Select-Object -First 1
                if (-not $apply) { throw 'Packaged projection apply action is missing' }
                Click-OwnWindowButton $subWindow $apply
                Start-Sleep -Milliseconds 500
                $applied = @(Get-Buttons $mainWindow | Where-Object {
                    $_.Current.Name -like '*EPSG:32650*'
                })
                if ($applied.Count -ne 1) { throw 'Packaged projection default zone 50 was not applied' }
                Write-Output 'PACKAGED_PROJECTION_SETTINGS_APPLY_UTM50_PASS'
            } else {
                $cancel = @($subButtons | Where-Object { $_.Current.Name -eq '取消' }) |
                    Select-Object -First 1
                if (-not $cancel) { throw 'Packaged Helmert Cancel action is missing' }
                Click-OwnWindowButton $subWindow $cancel
                Write-Output 'PACKAGED_HELMERT_SETTINGS_OPEN_CANCEL_PASS'
            }
        }
        if ($Scenario -eq 'crs') {
            $search = @($allControls | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit
            }) | Select-Object -First 1
            if (-not $search) { throw "Packaged CRS search field not accessible" }
            $search.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue('EPSG:32650')
            Start-Sleep -Milliseconds 750
            $list = $dialogRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                [System.Windows.Automation.Condition]::TrueCondition)
            $matches = @($list | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::ListItem -and
                $_.Current.Name -like '*EPSG:32650*'
            })
            if ($matches.Count -ne 1) { throw "Packaged CRS search did not return exactly one EPSG:32650" }
            $confirm = @(Get-Buttons $dialogWindow | Where-Object {
                $_.Current.Name -like '*使用此 CRS*'
            }) | Select-Object -First 1
            Click-OwnWindowButton $dialogWindow $confirm
            Start-Sleep -Milliseconds 600
            $changed = @(Get-Buttons $mainWindow | Where-Object {
                $_.Current.Name -like '*EPSG:32650*'
            })
            if ($changed.Count -ne 1) { throw "Packaged app failed to apply the selected source CRS" }
            Write-Output "PACKAGED_CRS_SELECT_32650_PASS"
        }
        if ($Scenario -eq 'batch') {
            $inputFile = Join-Path $tempDir 'input.csv'
            $outputFile = Join-Path $tempDir 'output.csv'
            $inputText = "id,lon,h,lat`r`nA,117,42,0`r`nB,error,15,5`r`n"
            [System.IO.File]::WriteAllText($inputFile, $inputText, [System.Text.UTF8Encoding]::new($false))
            $edits = @($allControls | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit
            })
            if ($edits.Count -ne 2) { throw "Expected two file path edits in packaged batch dialog" }
            $edits[0].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($inputFile)
            Start-Sleep -Milliseconds 750
            $edits[1].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($outputFile)
            $convert = @(Get-Buttons $dialogWindow | Where-Object {
                $_.Current.Name -like '*开始转换*'
            }) | Select-Object -First 1
            Click-OwnWindowButton $dialogWindow $convert
            for ($attempt = 0; $attempt -lt 60; $attempt++) {
                if (Test-Path -LiteralPath $outputFile -PathType Leaf) { break }
                Start-Sleep -Milliseconds 250
            }
            if (-not (Test-Path -LiteralPath $outputFile -PathType Leaf)) {
                throw "Packaged batch conversion did not write a CSV"
            }
            $records = @(Import-Csv -LiteralPath $outputFile -Encoding UTF8)
            if ($records.Count -ne 2 -or
                $records[0].conversion_status -ne 'ok' -or
                $records[1].conversion_status -ne 'error' -or
                $records[1].conversion_error -ne 'invalid_numeric_coordinate' -or
                $records[0].id -ne 'A' -or $records[1].id -ne 'B') {
                throw "Packaged batch output did not preserve expected successful/failed rows"
            }
            Write-Output "PACKAGED_BATCH_MAPPED_OK_ERROR_PASS"
            Write-Output "OUTPUT_COLUMNS=$(@($records[0].PSObject.Properties.Name) -join ',')"
        }
        if ($Scenario -eq 'batch_invalid') {
            $outputFile = Join-Path $tempDir 'existing.csv'
            $marker = "previous user content - must not change`r`n"
            [System.IO.File]::WriteAllText($outputFile, $marker, [System.Text.Encoding]::ASCII)
            $edits = @($allControls | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit
            })
            if ($edits.Count -ne 2) { throw "Expected two file path edits in packaged batch dialog" }
            $edits[0].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue(
                (Join-Path $tempDir 'nonexistent.csv'))
            $edits[1].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($outputFile)
            $convert = @(Get-Buttons $dialogWindow | Where-Object { $_.Current.Name -like '*开始转换*' }) |
                Select-Object -First 1
            Click-OwnWindowButton $dialogWindow $convert
            Start-Sleep -Milliseconds 500
            $actual = [System.IO.File]::ReadAllText($outputFile, [System.Text.Encoding]::ASCII)
            if ($actual -ne $marker) {
                throw "Invalid packaged batch input modified an existing output file"
            }
            Write-Output "PACKAGED_BATCH_INVALID_INPUT_NO_OVERWRITE_PASS"
        }
        if ($Scenario -eq 'settings') {
            $combos = @($allControls | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::ComboBox
            })
            if ($combos.Count -ne 2) { throw "Expected language and appearance combo boxes" }
            foreach ($combo in $combos) {
                $value = $combo.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
                Write-Output "SETTINGS_COMBO=$($combo.Current.Name) VALUE=$($value.Current.Value) READONLY=$($value.Current.IsReadOnly)"
            }
            $expanded = $combos[0].GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern)
            $expanded.Expand()
            Start-Sleep -Milliseconds 350
            $items = $combos[0].FindAll([System.Windows.Automation.TreeScope]::Descendants,
                [System.Windows.Automation.Condition]::TrueCondition)
            foreach ($item in $items) {
                Write-Output "LANGUAGE_ITEM=$($item.Current.ControlType.ProgrammaticName) :: $($item.Current.Name)"
                if ($item.Current.ControlType -eq [System.Windows.Automation.ControlType]::ListItem) {
                    Write-Output ('LANGUAGE_ITEM_PATTERNS=' + (@($item.GetSupportedPatterns() | ForEach-Object { $_.ProgrammaticName }) -join ','))
                }
            }
            $languageItem = @($items | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::ListItem -and
                $_.Current.Name -eq 'English'
            }) | Select-Object -First 1
            if (-not $languageItem) { throw "Cannot find English language item" }
            Click-OwnProcessElement $process.Id $languageItem
            Start-Sleep -Milliseconds 400
            Write-Output "LANGUAGE_AFTER=$($combos[0].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value)"
            $themeExpanded = $combos[1].GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern)
            $themeExpanded.Expand()
            Start-Sleep -Milliseconds 300
            $themes = $combos[1].FindAll([System.Windows.Automation.TreeScope]::Descendants,
                [System.Windows.Automation.Condition]::TrueCondition)
            $dark = @($themes | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::ListItem -and
                $_.Current.Name -in @('Dark', '深色')
            }) | Select-Object -First 1
            if (-not $dark) { throw "Cannot find Dark appearance item" }
            Click-OwnProcessElement $process.Id $dark
            Start-Sleep -Milliseconds 400
            Write-Output "THEME_AFTER=$($combos[1].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value)"
            $languageFile = Join-Path $tempDir 'language.json'
            $displayFile = Join-Path $tempDir 'display.json'
            if (-not (Test-Path -LiteralPath $languageFile) -or -not (Test-Path -LiteralPath $displayFile)) {
                throw "Packaged preferences were not saved in isolated configuration"
            }
            $savedLanguage = Get-Content -LiteralPath $languageFile -Raw | ConvertFrom-Json
            $savedDisplay = Get-Content -LiteralPath $displayFile -Raw | ConvertFrom-Json
            if ($savedLanguage.language -ne 'en' -or $savedDisplay.theme -ne 2) {
                throw "Packaged settings did not persist English/Dark"
            }
            Write-Output "PACKAGED_SETTINGS_ENGLISH_DARK_PERSIST_PASS"
        }
    }
} finally {
    $process.Refresh()
    if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force }
    if ([System.IO.Directory]::Exists($tempDir)) { [System.IO.Directory]::Delete($tempDir, $true) }
}
