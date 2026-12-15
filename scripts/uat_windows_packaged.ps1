# Native UI smoke-test helper for an isolated copy of the frozen Windows app.
# Posts mouse messages only to the test process; never moves the global cursor.
param(
    [ValidateSet('inspect', 'crs', 'batch', 'batch_invalid', 'batch_cancel', 'settings', 'projection', 'datum', 'datum_save', 'datum_reopen')]
    [string]$Scenario = 'inspect',
    [string]$ExePath = '',
    [switch]$AssertQtModulePaths,
    [switch]$AssertBindingModulePaths,
    [string]$ConfigDirectory = '',
    [ValidateRange(1.0, 2.0)]
    [double]$Scale = 1.0,
    [int]$WindowWidth = 0,
    [int]$WindowHeight = 0
)

$ErrorActionPreference = 'Stop'
$scenarioStatus = 'NOT_RUN'
$scenarioDetail = 'Scenario did not start'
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
    $ownerPid = [uint32]0
    if (-not $button -or $process.HasExited -or
        -not [CoordTestNative]::GetWindowThreadProcessId($window, [ref]$ownerPid) -or
        $ownerPid -ne $process.Id -or $button.Current.ProcessId -ne $process.Id) {
        throw 'BLOCKED: click target is missing or does not belong to the launched process'
    }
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
$exe = if ($ExePath) { [System.IO.Path]::GetFullPath($ExePath) } else {
    Join-Path $projectRoot 'dist/CoordMaster/CoordMaster.exe'
}
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Executable not found: $exe" }
# Never write into a caller's existing configuration or reuse fixed CSV names.
# A restart readback may seed its isolated directory with the specified draft.
$tempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("CoordMaster-Native-UAT-" + [guid]::NewGuid().ToString('N'))
[System.IO.Directory]::CreateDirectory($tempDir) | Out-Null
if ($Scenario -eq 'datum_reopen') {
    $draft = if ($ConfigDirectory) { Join-Path ([System.IO.Path]::GetFullPath($ConfigDirectory)) 'manual_operation.json' } else { '' }
    if (-not $draft -or -not (Test-Path -LiteralPath $draft -PathType Leaf)) {
        Write-Output 'SCENARIO datum_reopen BLOCKED: provide ConfigDirectory containing the previously saved draft'
        Write-Output 'RC5_OVERALL=INCOMPLETE'
        exit 2
    }
    [System.IO.File]::Copy($draft, (Join-Path $tempDir 'manual_operation.json'), $false)
}
Write-Output "PACKAGED_UAT_CONFIG_RETAINED=$tempDir"
$oldConfig = $env:COORDMASTER_CONFIG_DIR
$oldScale = $env:QT_SCALE_FACTOR
$oldProjNetwork = $env:PROJ_NETWORK
$env:PROJ_NETWORK = 'OFF'
$env:COORDMASTER_CONFIG_DIR = $tempDir
$env:QT_SCALE_FACTOR = $Scale.ToString([System.Globalization.CultureInfo]::InvariantCulture)
$process = $null
try {
    $process = Start-Process -FilePath $exe -WorkingDirectory $tempDir -PassThru
    $scenarioStatus = 'FAIL'
    $scenarioDetail = 'Scenario did not complete'

    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        Start-Sleep -Milliseconds 250
        $process.Refresh()
        if ($process.MainWindowHandle -ne [IntPtr]::Zero -or $process.HasExited) { break }
    }
    if ($process.MainWindowHandle -eq [IntPtr]::Zero) { throw "Frozen app did not open a main window" }
    $mainWindow = $process.MainWindowHandle
    if ($AssertQtModulePaths -or $AssertBindingModulePaths) {
        $expectedRoot = [System.IO.Path]::GetFullPath((Join-Path (Split-Path $exe -Parent) '_internal'))
        $expectedPrefix = $expectedRoot.TrimEnd([System.IO.Path]::DirectorySeparatorChar) +
            [System.IO.Path]::DirectorySeparatorChar
        $loadedModules = @(Get-Process -Id $process.Id -Module)
    }
    if ($AssertQtModulePaths) {
        $modules = @($loadedModules | Where-Object {
            $_.ModuleName -match '^Qt6(Core|Gui|Widgets|Network|Svg)\.dll$'
        })
        foreach ($requiredQt in @('Qt6Core.dll', 'Qt6Gui.dll', 'Qt6Widgets.dll')) {
            if (-not @($modules | Where-Object { $_.ModuleName -ieq $requiredQt }).Count) {
                throw "Expected Qt runtime module not loaded: $requiredQt"
            }
        }
        foreach ($module in $modules) {
            $actualPath = [System.IO.Path]::GetFullPath($module.FileName)
            if (-not $actualPath.StartsWith($expectedPrefix, [StringComparison]::OrdinalIgnoreCase)) {
                throw "Qt module loaded outside the isolated EXE tree: $actualPath"
            }
            Write-Output "PACKAGED_QT_MODULE_PATH=$actualPath"
        }
        Write-Output 'PACKAGED_QT_MODULE_PATHS_ISOLATED_PASS'
    }
    if ($AssertBindingModulePaths) {
        $bindings = @{
            'pyside6.abi3.dll' = 'pyside6.abi3.dll'
            'shiboken6.abi3.dll' = 'shiboken6.abi3.dll'
            'QtCore.pyd' = 'PySide6/QtCore.pyd'
            'QtGui.pyd' = 'PySide6/QtGui.pyd'
            'QtWidgets.pyd' = 'PySide6/QtWidgets.pyd'
            'Shiboken.pyd' = 'shiboken6/Shiboken.pyd'
        }
        foreach ($name in @($bindings.Keys | Sort-Object)) {
            $found = @($loadedModules | Where-Object { $_.ModuleName -ieq $name })
            if ($found.Count -ne 1) { throw "Expected exactly one loaded binding module: $name; found $($found.Count)" }
            $expected = [System.IO.Path]::GetFullPath((Join-Path $expectedRoot $bindings[$name]))
            $actual = [System.IO.Path]::GetFullPath($found[0].FileName)
            if (-not $actual.Equals($expected, [StringComparison]::OrdinalIgnoreCase)) {
                throw "Binding module loaded from unexpected path: $name actual=$actual"
            }
            Write-Output "PACKAGED_BINDING_MODULE_PATH=$actual"
        }
        Write-Output 'PACKAGED_BINDING_MODULE_PATHS_ISOLATED_PASS'
    }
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
            'crs' { 'EPSG:4978' }
            'batch' { '批量' }
            'batch_invalid' { '批量' }
            'batch_cancel' { '批量' }
            'settings' { '设置' }
            'projection' { '设置' }
            'datum' { '设置' }
            'datum_save' { '设置' }
            'datum_reopen' { '设置' }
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
        if ($dialogWindows.Count -ne 1) { throw "BLOCKED: expected one owned dialog after $Scenario; found $($dialogWindows.Count)" }

        $dialogWindow = $dialogWindows[0]
        $dialogRoot = [System.Windows.Automation.AutomationElement]::FromHandle($dialogWindow)
        $allControls = $dialogRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition)
        if ($Scenario -in @('projection', 'datum', 'datum_save', 'datum_reopen')) {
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
            if ($newWindows.Count -ne 1) { throw "BLOCKED: expected one packaged $Scenario subdialog" }
            $subWindow = $newWindows[0]
            $subRoot = [System.Windows.Automation.AutomationElement]::FromHandle($subWindow)
            Write-Output "SETTINGS_SUBDIALOG=$($subRoot.Current.Name)"
            $subButtons = @(Get-Buttons $subWindow)
            foreach ($subButton in $subButtons) {
                Write-Output "SUBDIALOG_BUTTON=$($subButton.Current.Name)"
            }
            if ($Scenario -in @('datum', 'datum_save', 'datum_reopen')) {
                $subControls = $subRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                    [System.Windows.Automation.Condition]::TrueCondition)
                foreach ($ctrl in $subControls) {
                    $type = $ctrl.Current.ControlType.ProgrammaticName
                    $patterns = @($ctrl.GetSupportedPatterns() | ForEach-Object { $_.ProgrammaticName })
                    Write-Output "HELMERT_CONTROL=$type :: $($ctrl.Current.Name) :: $($patterns -join ',')"
                }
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
            } elseif ($Scenario -eq 'datum') {
                $cancel = @($subButtons | Where-Object { $_.Current.Name -eq '取消' }) |
                    Select-Object -First 1
                if (-not $cancel) { throw 'Packaged Helmert Cancel action is missing' }
                Click-OwnWindowButton $subWindow $cancel
                Write-Output 'PACKAGED_HELMERT_SETTINGS_OPEN_CANCEL_PASS'
            } elseif ($Scenario -eq 'datum_save') {
                $values = @{
                    'dx (m)' = 12.25; 'dy (m)' = -4.5; 'dz (m)' = 0.125
                    'rx (arcsec)' = 0.0005; 'ry (arcsec)' = -0.0002
                    'rz (arcsec)' = 0.002; 's (ppm)' = 0.75
                }
                foreach ($name in $values.Keys) {
                    $spin = @($subControls | Where-Object {
                        $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Spinner -and
                        $_.Current.Name -eq $name
                    }) | Select-Object -First 1
                    if (-not $spin) { throw "Packaged Helmert spinbox missing: $name" }
                    $spin.GetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern).SetValue([double]$values[$name])
                }
                $enable = @($subControls | Where-Object {
                    $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::CheckBox -and
                    $_.Current.Name -like '*启用手动七参数*'
                }) | Select-Object -First 1
                if (-not $enable) { throw 'Packaged manual Helmert enable checkbox missing' }
                $toggle = $enable.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern)
                if ($toggle.Current.ToggleState -ne [System.Windows.Automation.ToggleState]::On) { $toggle.Toggle() }
                $save = @($subButtons | Where-Object { $_.Current.Name -eq '保存参数' }) | Select-Object -First 1
                if (-not $save) { throw 'Packaged Helmert save button missing' }
                Click-OwnWindowButton $subWindow $save
                $saved = Join-Path $tempDir 'manual_operation.json'
                for ($attempt = 0; $attempt -lt 40; $attempt++) {
                    if (Test-Path -LiteralPath $saved -PathType Leaf) { break }
                    Start-Sleep -Milliseconds 150
                }
                if (-not (Test-Path -LiteralPath $saved -PathType Leaf)) {
                    throw 'Packaged Helmert save did not create isolated manual_operation.json'
                }
                $spec = Get-Content -LiteralPath $saved -Raw | ConvertFrom-Json
                foreach ($name in $values.Keys) {
                    $key = $name.Split(' ')[0]
                    if ([math]::Abs([double]$spec.$key - [double]$values[$name]) -gt 0.0000001) {
                        throw "Persisted Helmert value differs: $key"
                    }
                }
                if ($spec.direction -ne 'forward' -or $spec.convention -ne 'position_vector') {
                    throw 'Persisted Helmert direction/convention mismatch'
                }
                Write-Output 'PACKAGED_HELMERT_DRAFT_JSON_OBSERVED'
                $closeDraft = @($subButtons | Where-Object { $_.Current.Name -eq '取消' }) | Select-Object -First 1
                if (-not $closeDraft) { throw 'Cannot close Helmert editor after saving draft' }
                Click-OwnWindowButton $subWindow $closeDraft
                for ($attempt = 0; $attempt -lt 40; $attempt++) {
                    if ($subWindow -notin [CoordTestNative]::VisibleWindows([uint32]$process.Id)) { break }
                    Start-Sleep -Milliseconds 150
                }
                if ($subWindow -in [CoordTestNative]::VisibleWindows([uint32]$process.Id)) {
                    throw 'BLOCKED: saved draft editor did not close before reopening'
                }
                $entryAgain = @((Get-Buttons $dialogWindow) | Where-Object {
                    $_.Current.Name -like '*基准转换参数*'
                }) | Select-Object -First 1
                if (-not $entryAgain) { throw 'Could not reopen Helmert editor' }
                Click-OwnWindowButton $dialogWindow $entryAgain
                $reopenWindow = [IntPtr]::Zero
                for ($attempt = 0; $attempt -lt 40; $attempt++) {
                    Start-Sleep -Milliseconds 150
                    $candidate = @([CoordTestNative]::VisibleWindows([uint32]$process.Id) |
                        Where-Object { $_ -ne $mainWindow -and $_ -ne $dialogWindow })
                    if ($candidate.Count -eq 1) { $reopenWindow = $candidate[0]; break }
                }
                if ($reopenWindow -eq [IntPtr]::Zero) { throw 'Helmert editor did not reopen' }
                $reopened = [System.Windows.Automation.AutomationElement]::FromHandle($reopenWindow)
                $reopenControls = $reopened.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                    [System.Windows.Automation.Condition]::TrueCondition)
                foreach ($name in $values.Keys) {
                    $spin = @($reopenControls | Where-Object {
                        $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Spinner -and
                        $_.Current.Name -eq $name
                    }) | Select-Object -First 1
                    if (-not $spin) { throw "Reopened Helmert spinbox missing: $name" }
                    $actual = $spin.GetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern).Current.Value
                    if ([math]::Abs($actual - [double]$values[$name]) -gt 0.0000001) {
                        throw "Reopened Helmert value differs: $name actual=$actual"
                    }
                }
                $reopenedToggle = @($reopenControls | Where-Object {
                    $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::CheckBox -and
                    $_.Current.Name -like '*启用手动七参数*'
                })
                if ($reopenedToggle.Count -ne 1) { throw 'BLOCKED: reopened mode checkbox not uniquely accessible' }
                $mode = $reopenedToggle[0].GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern)
                if ($mode.Current.ToggleState -ne [System.Windows.Automation.ToggleState]::Off) {
                    throw 'Saving a draft unexpectedly enabled manual mode'
                }
                Write-Output 'PACKAGED_HELMERT_REOPEN_VALUES_PASS_MANUAL_MODE_OFF'
                $mode.Toggle()
                $apply = @(Get-Buttons $reopenWindow | Where-Object { $_.Current.Name -eq '应用模式' })
                if ($apply.Count -ne 1) { throw 'BLOCKED: Apply mode button not uniquely accessible' }
                Click-OwnWindowButton $reopenWindow $apply[0]
                for ($attempt = 0; $attempt -lt 40; $attempt++) {
                    if ($reopenWindow -notin [CoordTestNative]::VisibleWindows([uint32]$process.Id)) { break }
                    Start-Sleep -Milliseconds 150
                }
                if ($reopenWindow -in [CoordTestNative]::VisibleWindows([uint32]$process.Id)) {
                    throw 'BLOCKED: Apply mode did not close the owned editor'
                }
                $mainRoot = [System.Windows.Automation.AutomationElement]::FromHandle($mainWindow)
                $badge = @($mainRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                    [System.Windows.Automation.Condition]::TrueCondition) | Where-Object {
                        ($_.Current.AutomationId -eq 'manualOperationStatus' -or
                            $_.Current.AutomationId.EndsWith('.manualOperationStatus')) -and
                        $_.Current.Name -eq '七参数 · forward'
                    })
                if ($badge.Count -ne 1) { throw 'BLOCKED: explicit activation badge not observable' }
                Write-Output 'PACKAGED_HELMERT_EXPLICIT_MODE_BADGE_OBSERVED'
                $scenarioStatus = 'BLOCKED'
                $scenarioDetail = 'Draft and activation badge checked; direction/convention UI readback and same-config fresh-process restart remain unverified'
            } else {
                $expectedValues = @{
                    'dx (m)' = 12.25; 'dy (m)' = -4.5; 'dz (m)' = 0.125
                    'rx (arcsec)' = 0.0005; 'ry (arcsec)' = -0.0002
                    'rz (arcsec)' = 0.002; 's (ppm)' = 0.75
                }
                foreach ($name in $expectedValues.Keys) {
                    $spin = @($subControls | Where-Object {
                        $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Spinner -and
                        $_.Current.Name -eq $name
                    }) | Select-Object -First 1
                    if (-not $spin) { throw "Restarted Helmert spinbox missing: $name" }
                    $value = $spin.GetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern).Current.Value
                    if ([math]::Abs($value - [double]$expectedValues[$name]) -gt 0.0000001) {
                        throw "Restarted Helmert value differs: $name actual=$value"
                    }
                }
                $enabled = @($subControls | Where-Object {
                    $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::CheckBox -and
                    $_.Current.Name -like '*启用手动七参数*'
                }) | Select-Object -First 1
                if (-not $enabled) { throw 'Restarted Helmert enable checkbox is missing' }
                $toggle = $enabled.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern)
                if ($toggle.Current.ToggleState -ne [System.Windows.Automation.ToggleState]::Off) {
                    throw 'Saved Helmert parameters must not silently enable manual mode at startup'
                }
                $close = @($subButtons | Where-Object { $_.Current.Name -eq '取消' }) |
                    Select-Object -First 1
                Click-OwnWindowButton $subWindow $close
                Write-Output 'PACKAGED_HELMERT_SEEDED_PROCESS_READBACK_PASS_MANUAL_MODE_OFF'
                $scenarioStatus = 'BLOCKED'
                $scenarioDetail = 'Seeded draft readback observed; same-config restart and activation transition are not verified'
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
                $_.Current.ControlType -in @([System.Windows.Automation.ControlType]::TreeItem, [System.Windows.Automation.ControlType]::DataItem) -and
                $_.Current.Name -like '*EPSG:32650*'
            })
            if ($matches.Count -ne 1) { throw "BLOCKED: expected one accessible EPSG:32650 row; found $($matches.Count)" }
            Click-OwnProcessElement $process.Id $matches[0]
            Start-Sleep -Milliseconds 250
            $confirm = @(Get-Buttons $dialogWindow | Where-Object {
                $_.Current.Name -like '*使用此 CRS*'
            }) | Select-Object -First 1
            Click-OwnWindowButton $dialogWindow $confirm
            Start-Sleep -Milliseconds 600
            $changed = @(Get-Buttons $mainWindow | Where-Object {
                $_.Current.Name -like '*EPSG:32650*'
            })
            if ($changed.Count -ne 1) { throw "BLOCKED: applied source CRS label not uniquely observable" }
            Write-Output 'PACKAGED_CRS_APPLIED_LABEL_OBSERVED'
            $root = [System.Windows.Automation.AutomationElement]::FromHandle($mainWindow)
            $controls = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                [System.Windows.Automation.Condition]::TrueCondition)
            $fields = @{}
            foreach ($name in @('lineEdit_6', 'lineEdit_7', 'lineEdit_8', 'lineEdit_18', 'lineEdit_19', 'projectedHeight')) {
                $element = @($controls | Where-Object {
                    $_.Current.AutomationId -eq $name -or $_.Current.AutomationId.EndsWith(".$name")
                })
                if ($element.Count -ne 1) { throw "BLOCKED: CRS field $name is not uniquely accessible" }
                $valuePattern = $null
                if (-not $element[0].TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$valuePattern)) {
                    throw "BLOCKED: CRS field $name does not expose ValuePattern"
                }
                $fields[$name] = $valuePattern
            }
            $fields['lineEdit_6'].SetValue('0')
            $fields['lineEdit_7'].SetValue('117')
            $fields['lineEdit_8'].SetValue('42')
            $convert = @(Get-Buttons $mainWindow | Where-Object { $_.Current.Name -eq '转换' })
            if ($convert.Count -ne 1) { throw 'BLOCKED: main Convert button is not uniquely accessible' }
            Click-OwnWindowButton $mainWindow $convert[0]
            $outputNames = @('lineEdit_18', 'lineEdit_19', 'projectedHeight')
            for ($attempt = 0; $attempt -lt 40; $attempt++) {
                $values = @($outputNames | ForEach-Object { $fields[$_].Current.Value })
                if (@($values | Where-Object { -not $_ }).Count -eq 0) { break }
                Start-Sleep -Milliseconds 150
            }
            if (@($values | Where-Object { -not $_ }).Count) { throw 'BLOCKED: projected numeric results not observable' }
            $expected = @(500000.0, 0.0, 42.0)
            for ($index = 0; $index -lt $expected.Count; $index++) {
                $actual = [double]::Parse($values[$index], [System.Globalization.CultureInfo]::InvariantCulture)
                if ([double]::IsNaN($actual) -or [math]::Abs($actual - $expected[$index]) -gt 0.05) {
                    throw "Projected value $($outputNames[$index]) differs: $actual"
                }
            }
            Write-Output "PACKAGED_CRS_UTM50_VALUES=$($values -join ',')"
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
            Write-Output "PACKAGED_BATCH_ROWS_OBSERVED"
            Write-Output "OUTPUT_COLUMNS=$(@($records[0].PSObject.Properties.Name) -join ',')"
            $scenarioStatus = 'BLOCKED'
            $scenarioDetail = 'Mapping, inline completion and CSV safety cases require separate RC5 assertions'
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
            Write-Output "PACKAGED_BATCH_INVALID_INPUT_SENTINEL_OBSERVED"
            $scenarioStatus = 'BLOCKED'
            $scenarioDetail = 'Sentinel unchanged; invalid-input feedback was not verified'
        }
        if ($Scenario -eq 'batch_cancel') {
            $inputFile = Join-Path $tempDir 'large-input.csv'
            $outputFile = Join-Path $tempDir 'existing-output.csv'
            $sentinel = "unchanged original output, even if conversion is cancelled`r`n"
            [System.IO.File]::WriteAllText($outputFile, $sentinel, [System.Text.Encoding]::ASCII)
            $writer = [System.IO.StreamWriter]::new($inputFile, $false, [System.Text.UTF8Encoding]::new($false))
            try {
                $writer.WriteLine('id,lon,h,lat')
                for ($index = 0; $index -lt 250000; $index++) {
                    $writer.WriteLine("P$index,117,42,0")
                }
            } finally { $writer.Dispose() }
            $edits = @($allControls | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit
            })
            if ($edits.Count -ne 2) { throw 'Expected two CSV file path edits in packaged batch dialog' }
            $edits[0].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($inputFile)
            Start-Sleep -Milliseconds 600
            $edits[1].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($outputFile)
            $convert = @(Get-Buttons $dialogWindow | Where-Object { $_.Current.Name -like '*开始转换*' }) |
                Select-Object -First 1
            Click-OwnWindowButton $dialogWindow $convert
            $confirmation = @()
            for ($attempt = 0; $attempt -lt 40; $attempt++) {
                Start-Sleep -Milliseconds 150
                $confirmation = @([CoordTestNative]::VisibleWindows([uint32]$process.Id) | Where-Object {
                    $_ -ne $mainWindow -and $_ -ne $dialogWindow -and
                    [System.Windows.Automation.AutomationElement]::FromHandle($_).Current.Name -match '确认替换|Confirm replacement'
                })
                if ($confirmation.Count -gt 0) { break }
            }
            if ($confirmation.Count -ne 1) { throw 'BLOCKED: replacement confirmation not uniquely accessible' }
            $yes = @(Get-Buttons $confirmation[0] | Where-Object { $_.Current.Name -match '^(是|Yes|&Yes|是\(&Y\))$' })
            if ($yes.Count -ne 1) { throw 'BLOCKED: replacement confirmation Yes button not uniquely accessible' }
            Click-OwnWindowButton $confirmation[0] $yes[0]
            $progress = @($allControls | Where-Object {
                $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::ProgressBar
            }) | Select-Object -First 1
            if (-not $progress) { throw 'BLOCKED: packaged batch progress bar is not accessible' }
            $range = $progress.GetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern)
            $progressSeen = $false
            for ($attempt = 0; $attempt -lt 150; $attempt++) {
                Start-Sleep -Milliseconds 100
                if ($range.Current.Value -gt 512) { $progressSeen = $true; break }
            }
            if (-not $progressSeen) { throw 'BLOCKED: no in-flight conversion progress observed' }
            $cancel = @(Get-Buttons $dialogWindow | Where-Object { $_.Current.Name -like '*取消任务*' }) |
                Select-Object -First 1
            if (-not $cancel -or -not $cancel.Current.IsEnabled -or $convert.Current.IsEnabled) {
                throw 'BLOCKED: cancellation could not be requested while conversion was active'
            }
            Write-Output "PACKAGED_BATCH_PROGRESS_BEFORE_CANCEL=$($range.Current.Value)"
            Click-OwnWindowButton $dialogWindow $cancel
            for ($attempt = 0; $attempt -lt 100; $attempt++) {
                Start-Sleep -Milliseconds 150
                $convert = @(Get-Buttons $dialogWindow | Where-Object { $_.Current.Name -like '*开始转换*' }) |
                    Select-Object -First 1
                if ($convert.Current.IsEnabled) { break }
            }
            if (-not $convert.Current.IsEnabled) { throw 'Cancelled batch worker did not finish promptly' }
            $actual = [System.IO.File]::ReadAllText($outputFile, [System.Text.Encoding]::ASCII)
            if ($actual -ne $sentinel) { throw 'Cancelled packaged batch overwrote the existing output file' }
            $leftovers = @(Get-ChildItem -LiteralPath $tempDir -Filter '.existing-output.csv.*.tmp')
            if ($leftovers.Count -ne 0) { throw 'Cancelled packaged batch left intermediate output files' }
            $status = @($dialogRoot.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                [System.Windows.Automation.Condition]::TrueCondition) | Where-Object {
                    $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Text -and
                    -not $_.Current.IsOffscreen -and $_.Current.Name -match '已取消，原输出文件未修改'
                })
            if ($status.Count -eq 0) { throw 'BLOCKED: terminal cancellation status is not observable' }
            Write-Output 'PACKAGED_BATCH_INFLIGHT_CANCEL_ATOMIC_PASS'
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
    if ($scenarioStatus -eq 'FAIL') {
        $scenarioStatus = 'PASS'
        $scenarioDetail = 'Selected scenario assertions completed; this is not overall RC5 acceptance'
    }
} catch {
    $scenarioDetail = $_.Exception.Message
    $scenarioStatus = if ($scenarioDetail -like 'BLOCKED:*') { 'BLOCKED' } else { 'FAIL' }
} finally {
    $env:COORDMASTER_CONFIG_DIR = $oldConfig
    $env:QT_SCALE_FACTOR = $oldScale
    $env:PROJ_NETWORK = $oldProjNetwork
    if ($null -ne $process) {
        try {
            $process.Refresh()
            if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force -ErrorAction Stop }
        } catch {
            $scenarioStatus = 'FAIL'
            $scenarioDetail = "Owned process cleanup failed: $($_.Exception.Message)"
        }
    }
    Write-Output "SCENARIO $Scenario ${scenarioStatus}: $scenarioDetail"
    Write-Output 'RC5_OVERALL=INCOMPLETE'
}
if ($scenarioStatus -eq 'FAIL') { exit 1 }
if ($scenarioStatus -in @('BLOCKED', 'NOT_RUN')) { exit 2 }
exit 2
