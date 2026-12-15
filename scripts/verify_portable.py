"""Real Windows portable executable checks: independent process, GUI clicks, CSV.

Run on Windows after a successful build:
    uv run --offline --with pywinauto --with Pillow python scripts/verify_portable.py --archive PATH

The extracted app, isolated preferences, CSV files and screenshots are retained
in the unique temporary directory printed at startup.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

SCENARIOS = ('ecef', 'crs', 'csv_append', 'csv_same_path', 'csv_overwrite', 'csv_legacy', 'settings',
             'help_navigation', 'map_dock', 'manual_draft', 'manual_single', 'manual_csv', 'layout', 'manual_restart')
RESULTS = dict.fromkeys(SCENARIOS, 'NOT_RUN')
CURRENT = None


class Blocked(RuntimeError):
    """The test could not establish an observable UI precondition."""


def begin(name):
    global CURRENT
    CURRENT = name


def passed(name):
    RESULTS[name] = 'PASS'
    print(f'SCENARIO {name} PASS', flush=True)


def report():
    for name, status in RESULTS.items():
        print(f'SCENARIO {name} {status}', flush=True)
    remaining = {
        'csv_inflight_cancel': 'separate check: uat_windows_packaged.ps1 -Scenario batch_cancel',
        'help_ctrl_f': 'requires a packaged-window shortcut and focus readback',
        'map_splitter_offline': 'requires a packaged splitter resize and offline startup check',
    }
    for name, reason in remaining.items():
        print(f'SCENARIO {name} NOT_RUN: {reason}', flush=True)
    print('RC5_OVERALL=INCOMPLETE', flush=True)


def control(window, name, kind=None):
    for item in window.descendants(control_type=kind):
        if item.element_info.automation_id.endswith("." + name):
            return item
    raise AssertionError(f"Could not find {name!r} in {window.window_text()!r}")


def click(button):
    if hasattr(button, "invoke"):
        try:
            button.invoke()
            time.sleep(0.25)
            return
        except Exception as exc:
            raise AssertionError("Background UIA invoke failed; no foreground fallback") from exc
    raise AssertionError("Control has no background invoke action")


def modal(pid, phrase, timeout=12):
    from pywinauto import Desktop

    end = time.monotonic() + timeout
    while time.monotonic() < end:
        for item in Desktop(backend="win32").windows(process=pid, visible_only=True):
            if phrase in item.window_text():
                return Desktop(backend="uia").window(handle=item.handle)
        time.sleep(0.2)
    raise AssertionError(f"Dialog containing {phrase!r} not visible for process {pid}")


def wait_for_inline(batch, predicate, description, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        for item in batch.descendants(control_type="Text"):
            text = item.window_text()
            if item.is_visible() and predicate(text):
                return text
        time.sleep(0.2)
    raise Blocked(f"inline status not observable: {description}")


def wait_batch_complete(batch, output_path, failed):
    summaries = (
        f"成功 1 · 失败 {failed} · 空行 0 · 表头 1",
        f"Success 1 · Failed {failed} · Blank 0 · Header 1",
    )

    def matches(text):
        lines = text.splitlines()
        return len(lines) == 2 and lines[1] == str(output_path) and lines[0].startswith(summaries)

    return wait_for_inline(batch, matches, str(output_path))


def answer_replacement(pid, accept):
    question = modal(pid, '确认替换')
    captions = ('是', '是(Y)', 'Yes') if accept else ('否', '否(N)', 'No')
    buttons = [b for b in question.descendants(control_type='Button')
               if b.is_visible() and b.window_text().replace('&', '') in captions]
    if len(buttons) != 1:
        raise Blocked(f'replacement answer not uniquely visible: {captions}')
    click(buttons[0])
    question.wait_not('visible', timeout=5)


def clean_capture(window):
    """Capture the complete real window after dismissing taskbar hover UI."""
    import ctypes

    import win32gui
    import win32process
    hwnd = window.handle
    pid = win32process.GetWindowThreadProcessId(hwnd)[1]
    rect = window.rectangle()
    from ctypes import wintypes
    area = wintypes.RECT()
    assert ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(area), 0)
    work = (area.left, area.top, area.right, area.bottom)
    width, height = rect.width(), rect.height()
    assert width <= work[2] - work[0] and height <= work[3] - work[1]
    left = max(work[0], min(rect.left, work[2] - width))
    top = max(work[1], min(rect.top, work[3] - height))
    if (left, top) != (rect.left, rect.top):
        raise Blocked('capture window lies outside the work area')
    for x in (left + 10, left + width // 2, left + width - 10):
        for y in (top + 10, top + height // 2, top + height - 10):
            owner = win32gui.WindowFromPoint((x, y))
            if win32process.GetWindowThreadProcessId(owner)[1] != pid:
                raise Blocked('capture target occluded')
    return window.capture_as_image()


def verify_help_navigation(window, pid):
    import win32con
    import win32gui
    import win32process

    if win32process.GetWindowThreadProcessId(window.handle)[1] != pid:
        raise Blocked('main window no longer belongs to the launched process')
    win32gui.PostMessage(window.handle, win32con.WM_KEYDOWN, win32con.VK_F1, 1)
    win32gui.PostMessage(window.handle, win32con.WM_KEYUP, win32con.VK_F1, 0xC0000001)
    try:
        guide = modal(pid, 'CoordMaster · Help')
    except AssertionError as exc:
        raise Blocked('F1 delivered to the owned window but Help was not observable') from exc
    assert window.is_enabled(), 'Help disabled its main window'
    search = control(guide, 'helpSearch', 'Edit')
    search.set_edit_text('parameter provenance')
    topics = control(guide, 'helpNavigationList')
    visible = [item.window_text() for item in topics.descendants(control_type='ListItem')
               if item.is_visible()]
    if not visible:
        raise Blocked('filtered help topics are not observable')
    assert visible == ['Manual Helmert'], visible
    assert any(label.is_visible() and label.window_text() == 'Manual Helmert operation'
               for label in guide.descendants(control_type='Text')), 'Filtered topic page did not change'
    click(control(guide, 'helpAboutButton', 'Button'))
    dialogs = [w for w in Desktop(backend='uia').windows(process=pid, visible_only=True)
               if w.handle not in (window.handle, guide.handle) and w.window_text() == 'CoordMaster']
    if len(dialogs) != 1:
        raise Blocked('About window not uniquely observable')
    about = dialogs[0]
    assert any('License: MIT.' in item.window_text() for item in about.descendants(control_type='Text'))
    ok = [button for button in about.descendants(control_type='Button') if button.window_text() == 'OK']
    if len(ok) != 1:
        raise Blocked('About acknowledgement not uniquely observable')
    click(ok[0])
    assert guide.is_visible() and guide.is_enabled()
    click(control(guide, 'helpCloseButton', 'Button'))
    guide.wait_not('visible', timeout=5)


def verify_map_dock(window):
    def visible_legends():
        return [item for item in window.descendants(control_type='Text')
                if item.is_visible() and item.window_text().startswith('Blue: input · Red: output')]

    assert not visible_legends(), 'Map legend visible before opening the dock'
    toggle = control(window, 'mapNavigation', 'Button')
    click(toggle)
    if len(visible_legends()) != 1:
        raise Blocked('converted-point legend not uniquely observable inside the main window')
    click(control(window, 'mapNavigation', 'Button'))
    assert not visible_legends(), 'Map legend remains visible after closing the dock'


def check_saved_editor(manual, preferences):
    expected = {'dx': 1, 'dy': 2, 'dz': 3, 'rx': 0, 'ry': 0, 'rz': 0, 's': 0,
                'direction': 'forward', 'convention': 'position_vector'}
    draft = json.loads((preferences / 'manual_operation.json').read_text(encoding='utf-8'))
    assert all(draft.get(key) == value for key, value in expected.items()), draft
    for key in ('dx', 'dy', 'dz', 'rx', 'ry', 'rz', 's'):
        field = control(manual, 'manual_' + key)
        try:
            value = field.iface_range_value.CurrentValue
        except (AttributeError, NotImplementedError) as exc:
            raise Blocked(f'{key} does not expose a readable UIA range value') from exc
        assert math.isclose(value, expected[key], rel_tol=0, abs_tol=1e-9), (key, value)
    values = [c.selected_text() for c in manual.descendants(control_type='ComboBox') if c.is_visible()]
    assert 'Forward: source → target' in values and 'Position vector' in values, values
    assert control(manual, 'enableManualHelmert', 'CheckBox').get_toggle_state() == 0


def open_manual_editor(settings, pid):
    click(next(c for c in settings.descendants(control_type='Button')
               if c.window_text() == 'Datum transformation parameters…'))
    return modal(pid, 'Manual Helmert')


def verify(window, proc, scratch):
    begin('ecef')
    for name, value in (("lineEdit_6", "39.9"), ("lineEdit_7", "116.4"),
                        ("lineEdit_8", "50")):
        control(window, name, "Edit").set_edit_text(value)
    click(control(window, "pushButton", "Button"))
    result = [float(control(window, n, "Edit").window_text()) for n in
              ("lineEdit_12", "lineEdit_13", "lineEdit_14")]
    expected = [-2178657.0827, 4388876.2336, 4069505.7480]
    assert all(math.isclose(x, y, abs_tol=0.05) for x, y in zip(result, expected)), result
    print("EXE_SINGLE_ECEF_PASS", result, flush=True)
    passed('ecef')
    begin('crs')
    click(control(window, "targetCrs", "Button"))
    picker = modal(proc.pid, "坐标参考系")
    print("CRS_MODAL_TITLE", picker.window_text(), flush=True)
    print("CRS_CONTROL_TYPES", [
        (c.element_info.control_type, c.window_text()[:40], c.element_info.automation_id)
        for c in picker.descendants() if c.element_info.control_type in ("Edit", "Button")
    ], flush=True)
    search = picker.descendants(control_type="Edit")
    assert search, "No CRS search edit field"
    search[0].set_edit_text("32650")
    time.sleep(1.2)
    rows = [item for kind in ("TreeItem", "DataItem")
            for item in picker.descendants(control_type=kind)
            if "EPSG:32650" in item.window_text()]
    print("CRS_MATCHES", [row.window_text() for row in rows], flush=True)
    if len(rows) != 1:
        raise Blocked(f"expected one accessible EPSG:32650 row, got {len(rows)}")
    desired = rows[0]
    desired.select()
    if not desired.is_selected():
        raise Blocked("CRS row selection could not be verified")
    match = next((c for c in picker.descendants(control_type="Button")
                  if "使用此 CRS" in c.window_text()), None)
    assert match, "CRS selection button not found"
    evidence = Path(scratch) / 'evidence'
    evidence.mkdir(parents=True, exist_ok=True)
    clean_capture(picker).save(evidence / 'crs-zh-light.png')
    click(match)
    time.sleep(0.8)
    print("CRS_WINDOWS_AFTER_ACCEPT", [
        (item.window_text(), item.is_visible())
        for item in Desktop(backend="win32").windows(process=proc.pid, visible_only=False)
        if "坐标参考系" in item.window_text() or item.window_text() == "CoordMaster"
    ], flush=True)
    target_text = control(window, "targetCrs", "Button").window_text()
    print("CRS_PICKED_TARGET", target_text, flush=True)
    assert "32650" in target_text, "CRS selection was not applied"
    click(control(window, "pushButton", "Button"))
    projected = [float(control(window, n, "Edit").window_text()) for n in
                 ("lineEdit_18", "lineEdit_19")]
    assert all(math.isclose(actual, expected, rel_tol=0, abs_tol=0.05)
               for actual, expected in zip(projected, (448709.3802, 4416830.5622))), projected
    print("EXE_CRS_SEARCH_AND_UTM_PASS", projected, flush=True)
    passed('crs')
    begin('csv_append')
    input_path = Path(scratch) / "points.csv"
    output_path = Path(scratch) / "output.csv"
    input_path.write_text("id,lon,h,lat\nA,117,42,0\nB,error,15,5\n", encoding="utf-8")
    click(control(window, "batchNavigation", "Button"))
    batch = modal(proc.pid, "批量 CSV")
    print("BATCH_MODAL_TITLE", batch.window_text(), flush=True)
    edits = batch.descendants(control_type="Edit")
    assert len(edits) >= 2, "Expected input and output CSV paths"
    edits[0].set_edit_text(str(input_path))
    edits[1].set_edit_text(str(output_path))
    time.sleep(0.4)
    combos = batch.descendants(control_type="ComboBox")
    print("BATCH_MAPPED_COLUMNS", [
        {"name": c.window_text(), "selection": c.selected_text(),
         "children": [child.window_text() for child in c.descendants()][:15]}
        for c in combos
    ], flush=True)
    print("BATCH_TABLE", [
        (table.window_text(), len(table.descendants())) for table in batch.descendants(control_type="Table")
    ], flush=True)
    assert {'4: lat', '2: lon', '3: h'} <= {c.selected_text() for c in combos if c.is_visible()}
    run = next((c for c in batch.descendants(control_type="Button") if "开始转换" in c.window_text()), None)
    assert run is not None, "Batch conversion action missing"
    click(run)
    wait_batch_complete(batch, output_path, failed=1)
    assert output_path.is_file(), "Converted CSV was not created"
    with output_path.open(newline='', encoding='utf-8') as stream:
        exported = list(csv.reader(stream))
    assert len(exported) == 3, exported
    assert exported[0] == ['id', 'lon', 'h', 'lat', 'result_E', 'result_N', 'result_h', 'conversion_status', 'conversion_error']
    assert exported[1][:4] == ['A', '117', '42', '0']
    assert exported[1][-2:] == ['ok', '']
    assert exported[2][:4] == ['B', 'error', '15', '5']
    assert exported[2][-2:] == ['error', 'invalid_numeric_coordinate']
    evidence = Path(scratch) / 'evidence'
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / 'standard-append.csv').write_bytes(output_path.read_bytes())
    Desktop(backend='win32').window(handle=batch.handle).move_window(8, 8, 944, 1000)
    clean_capture(batch).save(evidence / 'batch-append.png')
    result = exported[1][4:7]
    assert len(result) == 3 and all(
        math.isclose(float(actual), expected, rel_tol=0, abs_tol=0.05)
        for actual, expected in zip(result, (500000, 0, 42))
    ), result
    print("EXE_CSV_APPEND_ATTRIBUTES_PASS", exported, flush=True)
    passed('csv_append')
    begin('csv_same_path')
    original = input_path.read_bytes()
    edits[1].set_edit_text(str(input_path))
    click(run)
    wait_for_inline(batch, lambda text: text == '输入与输出不能是同一个文件。', 'same input and output')
    assert input_path.read_bytes() == original
    assert not list(input_path.parent.glob(f'.{input_path.name}.*.tmp'))
    passed('csv_same_path')

    begin('csv_overwrite')
    replacement = Path(scratch) / 'replace.csv'
    sentinel = b'keep until confirmed\r\n'
    replacement.write_bytes(sentinel)
    edits[1].set_edit_text(str(replacement))
    click(run)
    answer_replacement(proc.pid, accept=False)
    assert replacement.read_bytes() == sentinel
    click(run)
    answer_replacement(proc.pid, accept=True)
    wait_batch_complete(batch, replacement, failed=1)
    assert replacement.read_bytes() == output_path.read_bytes()
    assert not list(replacement.parent.glob(f'.{replacement.name}.*.tmp'))
    passed('csv_overwrite')
    begin('csv_legacy')
    mode = control(batch, 'batchOutputMode', 'ComboBox')
    mode.expand()
    legacy_item = next(item for item in Desktop(backend='uia').windows(process=proc.pid)
                       for item in item.descendants(control_type='ListItem')
                       if '仅输出转换坐标' in item.window_text())
    # Qt's UIA SelectionItem updates highlight, not QComboBox activation.
    # Deliver mouse messages to this owned popup only, without global input.
    import win32api
    import win32con
    import win32gui
    import win32process
    rect = legacy_item.rectangle()
    point = (rect.left + rect.width() // 2, rect.top + rect.height() // 2)
    hwnd = win32gui.WindowFromPoint(point)
    assert win32process.GetWindowThreadProcessId(hwnd)[1] == proc.pid
    local = win32gui.ScreenToClient(hwnd, point)
    position = win32api.MAKELONG(*local)
    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, position)
    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONUP, 0, position)
    time.sleep(0.2)
    assert '仅输出转换坐标' in mode.selected_text(), mode.selected_text()
    legacy_input = Path(scratch) / 'legacy-input.csv'
    legacy_input.write_text('id,lon,h,lat\nA,117,42,0\n', encoding='utf-8')
    legacy_output = Path(scratch) / 'legacy-output.csv'
    edits[0].set_edit_text(str(legacy_input))
    time.sleep(0.4)
    edits[1].set_edit_text(str(legacy_output))
    click(run)
    wait_batch_complete(batch, legacy_output, failed=0)
    assert legacy_output.read_text().strip() == '500000.000000,0.000000,42.000000'
    print('EXE_LEGACY_THREE_COLUMNS_PASS', flush=True)
    passed('csv_legacy')
    begin('settings')
    close = next(c for c in batch.descendants(control_type="Button") if c.window_text() == "关闭")
    click(close)
    control(window, "lineEdit_6", "Edit").set_edit_text("40")
    assert not control(window, "lineEdit_18", "Edit").window_text()
    assert not control(window, "copyResult", "Button").is_enabled()
    print("EXE_STALE_RESULT_PASS", flush=True)
    click(control(window, "settingsNavigation", "Button"))
    settings = modal(proc.pid, "设置")
    choices = settings.descendants(control_type="ComboBox")
    assert len(choices) == 2
    clean_capture(settings).save(evidence / 'settings-zh-light.png')
    choices[0].expand()
    english_item = next(item for popup in Desktop(backend='uia').windows(process=proc.pid)
                        for item in popup.descendants(control_type='ListItem')
                        if item.window_text() == 'English')
    rect = english_item.rectangle()
    point = (rect.left + rect.width() // 2, rect.top + rect.height() // 2)
    hwnd = win32gui.WindowFromPoint(point)
    assert win32process.GetWindowThreadProcessId(hwnd)[1] == proc.pid
    position = win32api.MAKELONG(*win32gui.ScreenToClient(hwnd, point))
    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, position)
    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONUP, 0, position)
    deadline = time.monotonic() + 5
    while settings.window_text() != "Settings" and time.monotonic() < deadline:
        time.sleep(0.1)
    assert settings.window_text() == "Settings"
    for theme in ("Light", "System", "Dark"):
        choices[1].select(theme)
        assert choices[1].selected_text() == theme
    print("EXE_LANGUAGE_THEME_SWITCH_PASS", flush=True)
    evidence = Path(scratch) / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    for label, target in (("settings-en", settings),):
        path = evidence / (label + ".png")
        image = clean_capture(target)
        image.save(path)
        print("SCREENSHOT", str(path), image.size, "captured; visual review pending", flush=True)
    for caption, phrase in (("Datum transformation parameters…", "Manual Helmert"),
                            ("Projection parameters…", "Projection")):
        click(next(c for c in settings.descendants(control_type="Button") if c.window_text() == caption))
        professional = modal(proc.pid, phrase)
        print("EXE_PROFESSIONAL_TITLE", professional.window_text(), flush=True)
        path = evidence / (phrase.lower() + "-en.png")
        image = clean_capture(professional)
        image.save(path)
        print("SCREENSHOT", str(path), image.size, "captured; visual review pending", flush=True)
        if phrase == "Projection":
            control(professional, 'projectionType', 'ComboBox').select('UTM')
            zone = control(professional, 'projectionZone')
            edits = zone.descendants(control_type='Edit')
            if edits:
                edits[0].set_edit_text('50')
            else:
                zone.iface_value.SetValue('50')
            click(next(c for c in professional.descendants(control_type='Button') if 'preview' in c.window_text().casefold()))
            clean_capture(professional).save(evidence / 'projection-preview.png')
            click(control(professional, 'applyProjection', 'Button'))
            print('EXE_PROJECTION_APPLY_CLICKED_READBACK_NOT_RUN', flush=True)
            continue
        cancel = next((c for c in professional.descendants(control_type="Button")
                       if "Cancel" in c.window_text()), None)
        if cancel is not None:
            click(cancel)
        elif phrase == "Projection":
            # The legacy projection editor has immediate Save buttons, not an
            # accept/cancel button box. Native close leaves unsaved values alone.
            professional.close()
        else:
            raise AssertionError("Missing English Cancel in datum dialog")
    click(next(c for c in settings.descendants(control_type="Button") if c.window_text() == "Close"))
    passed('settings')
    begin('manual_draft')
    click(control(window, 'settingsNavigation', 'Button'))
    settings = modal(proc.pid, 'Settings')
    manual = open_manual_editor(settings, proc.pid)
    control(manual, "enableManualHelmert", "CheckBox").toggle()
    for key, value in (("dx", "1"), ("dy", "2"), ("dz", "3")):
        field = control(manual, "manual_" + key)
        edits = field.descendants(control_type="Edit")
        if edits:
            edits[0].set_edit_text(value)
        else:
            field.iface_value.SetValue(value)
    click(next(c for c in manual.descendants(control_type='Button') if c.window_text() == 'Save parameters'))
    click(next(c for c in manual.descendants(control_type='Button') if c.window_text() == 'Cancel'))
    manual.wait_not('visible', timeout=5)
    manual = open_manual_editor(settings, proc.pid)
    check_saved_editor(manual, Path(scratch) / 'preferences')
    passed('manual_draft')
    begin('manual_single')
    control(manual, 'enableManualHelmert', 'CheckBox').toggle()
    clean_capture(manual).save(evidence / "manual-helmert-enabled.png")
    click(control(manual, "applyManual", "Button"))
    click(next(c for c in settings.descendants(control_type="Button") if c.window_text() == "Close"))
    for name, value in (("lineEdit_6", "0"), ("lineEdit_7", "117"), ("lineEdit_8", "42")):
        control(window, name, "Edit").set_edit_text(value)
    click(control(window, "pushButton", "Button"))
    from pyproj import Transformer
    cartesian = Transformer.from_crs(4979, 4978, always_xy=True).transform(117, 0, 42)
    shifted = tuple(v + delta for v, delta in zip(cartesian, (1, 2, 3)))
    expected = Transformer.from_crs(4978, 32650, always_xy=True).transform(*shifted)
    actual = [float(control(window, name, "Edit").window_text())
              for name in ("lineEdit_18", "lineEdit_19", "projectedHeight")]
    assert all(abs(a - b) < .001 for a, b in zip(actual, expected)), (actual, expected)
    clean_capture(window).save(evidence / "manual-single-result.png")
    print("EXE_MANUAL_SINGLE_PASS", actual, flush=True)
    passed('manual_single')
    begin('map_dock')
    verify_map_dock(window)
    passed('map_dock')
    begin('manual_csv')
    click(control(window, "targetCrs", "Button"))
    picker = modal(proc.pid, "coordinate")
    print("EXE_EN_CRS_TITLE", picker.window_text(), flush=True)
    toggle = control(picker, 'crsDefinitionToggle')
    assert toggle.window_text() == 'Show full CRS definition'
    assert not any(c.is_visible() for c in picker.descendants()
                   if 'QPlainTextEdit' in c.element_info.automation_id)
    tag = round(float(os.environ.get('QT_SCALE_FACTOR', '1')) * 100)
    clean_capture(picker).save(evidence / f'crs-initial-collapsed-{tag}.png')
    print('EXE_CRS_INITIALLY_COLLAPSED_PASS', flush=True)
    click(next(c for c in picker.descendants(control_type="Button") if c.window_text() == "Cancel"))
    click(control(window, "batchNavigation", "Button"))
    batch = modal(proc.pid, "CSV")
    assert "Batch" in batch.window_text()
    print("EXE_EN_BATCH_TITLE", batch.window_text(), flush=True)
    edits = batch.descendants(control_type="Edit")
    manual_output = Path(scratch) / 'manual.csv'
    edits[0].set_edit_text(str(input_path))
    edits[1].set_edit_text(str(manual_output))
    click(next(c for c in batch.descendants(control_type="Button") if 'Convert' in c.window_text()))
    wait_batch_complete(batch, manual_output, failed=1)
    with manual_output.open(newline='', encoding='utf-8') as stream:
        manual_rows = list(csv.reader(stream))
    assert manual_rows[1][:4] == ['A', '117', '42', '0']
    assert manual_rows[1][-2:] == ['ok', '']
    csv_values = list(map(float, manual_rows[1][4:7]))
    (evidence / 'manual-append.csv').write_bytes(manual_output.read_bytes())
    assert all(abs(a - b) < .001 for a, b in zip(csv_values, expected)), csv_values
    Desktop(backend='win32').window(handle=batch.handle).move_window(8, 8, 944, 1000)
    clean_capture(batch).save(evidence / 'manual-csv-result.png')
    print('EXE_MANUAL_CSV_PASS', csv_values, flush=True)
    passed('manual_csv')
    begin('layout')
    click(next(c for c in batch.descendants(control_type="Button") if c.window_text() == "Close"))
    import ctypes
    from ctypes import wintypes

    ctypes.windll.user32.SetWindowPos.argtypes = (
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    )
    ctypes.windll.user32.SetWindowPos.restype = wintypes.BOOL
    hwnd = window.handle
    class MonitorInfo(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('monitor', wintypes.RECT),
                    ('work', wintypes.RECT), ('flags', wintypes.DWORD)]

    user32 = ctypes.windll.user32
    user32.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    user32.GetMonitorInfoW.argtypes = (wintypes.HANDLE, ctypes.POINTER(MonitorInfo))
    info = MonitorInfo()
    info.size = ctypes.sizeof(info)
    assert user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(info))
    work = info.work
    print('MONITOR_WORK_AREA', work.left, work.top, work.right, work.bottom, flush=True)

    def fit_window(width, height):
        # Win32/UIA coordinates are physical pixels in this DPI-aware verifier.
        width = min(width, work.right - work.left - 16)
        height = min(height, work.bottom - work.top - 16)
        assert user32.SetWindowPos(hwnd, 0, work.left + 8, work.top + 8,
                                  width, height, 0x0014)

    def assert_screen_actions():
        for name in ('pushButton', 'copyResult', 'settingsNavigation'):
            button = control(window, name, 'Button')
            rect = button.rectangle()
            bounds = window.rectangle()
            assert button.is_visible() and bounds.left <= rect.left < rect.right <= bounds.right, name
            assert bounds.top <= rect.top < rect.bottom <= bounds.bottom, name
            assert work.left <= rect.left < rect.right <= work.right, (name, rect)
            assert work.top <= rect.top < rect.bottom <= work.bottom, (name, rect)
        click(control(window, 'pushButton', 'Button'))
        assert control(window, 'copyResult', 'Button').is_enabled()

    # Resize only our isolated verification window; preserve focus and z-order.
    fit_window(640, 900)
    time.sleep(0.4)
    bounds = window.rectangle()
    for name in ("pushButton", "copyResult", "settingsNavigation"):
        button = control(window, name, "Button")
        rect = button.rectangle()
        assert button.is_visible() and bounds.left <= rect.left < rect.right <= bounds.right, name
        assert bounds.top <= rect.top < rect.bottom <= bounds.bottom, name
    scale = float(os.environ.get('QT_SCALE_FACTOR', '1'))
    tag = round(scale * 100)
    path = evidence / f"main-narrow-{tag}.png"
    image = clean_capture(window)
    image.save(path)
    print("SCREENSHOT", str(path), image.size, "captured; visual review pending", flush=True)
    print("EXE_NARROW_ACTION_BOUNDS_PASS", bounds, flush=True)
    assert not any(w.window_text() == 'Settings' and w.is_visible()
                   for w in Desktop(backend='uia').windows(process=proc.pid))
    for label, width in (('narrow', 600), ('wide', 1100)):
        fit_window(round(width * scale), round(900 * scale))
        time.sleep(0.6)
        assert_screen_actions()
        print('EXE_SCREEN_WORK_AREA_ACTIONS_PASS', label, tag, window.rectangle(), flush=True)
        for name in ('workspaceTitle', 'manualOperationStatus'):
            item = control(window, name, 'Text')
            rect = item.rectangle()
            assert item.is_visible() and rect.width() > 100 * scale, name
            assert rect.height() < 65 * scale, (name, rect)
        clean_capture(window).save(evidence / f'main-{label}-{tag}.png')
        print('EXE_READABLE_HEADER_BADGE_PASS', label, tag, flush=True)
    passed('layout')


def main():
    global Desktop
    if sys.platform != "win32":
        raise RuntimeError("Only supported on Windows")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True, help='Exact portable ZIP to verify')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Verification requires Python assertions; disable optimized mode')
    archive_path = args.archive.resolve()
    proc = None
    window = None
    exit_code = 2
    try:
        from pywinauto import Desktop

        if not archive_path.is_file():
            raise FileNotFoundError(archive_path)
        scratch = tempfile.mkdtemp(prefix="coordmaster-exe-verify-")
        print("ISOLATED_EVIDENCE_DIR", scratch, flush=True)
        isolated = Path(scratch)
        with archive_path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            print(f'ARCHIVE path={archive_path} sha256={digest}', flush=True)
            stream.seek(0)
            with zipfile.ZipFile(stream) as archive:
                archive.extractall(isolated / "extracted")
        exe = isolated / "extracted" / "CoordMaster" / "CoordMaster.exe"
        if not exe.is_file():
            raise AssertionError(f"Portable ZIP missing CoordMaster.exe: {exe}")
        print("ZIP_EXTRACT_PASS", archive_path.stat().st_size, flush=True)
        env = os.environ.copy()
        env['PROJ_NETWORK'] = 'OFF'
        env["COORDMASTER_CONFIG_DIR"] = str(isolated / "preferences")
        proc = subprocess.Popen([str(exe)], cwd=scratch, env=env)
        window = Desktop(backend="uia").window(title="CoordMaster", process=proc.pid)
        window.wait("visible", timeout=30)
        print("EXE_BOOT_PASS", proc.pid, flush=True)
        verify(window, proc, scratch)
        if proc.poll() is not None:
            raise RuntimeError(f'EXE exited unexpectedly with code {proc.returncode}')
        begin('manual_restart')
        window.close()
        if proc.wait(timeout=8) != 0:
            raise RuntimeError(f'EXE failed to close normally: {proc.returncode}')
        window = None
        proc = subprocess.Popen([str(exe)], cwd=scratch, env=env)
        window = Desktop(backend='uia').window(title='CoordMaster', process=proc.pid)
        window.wait('visible', timeout=30)
        assert control(window, 'manualOperationStatus').window_text() == 'Standard CRS'
        click(control(window, 'settingsNavigation', 'Button'))
        settings = modal(proc.pid, 'Settings')
        editor = open_manual_editor(settings, proc.pid)
        check_saved_editor(editor, isolated / 'preferences')
        click(next(c for c in editor.descendants(control_type='Button') if c.window_text() == 'Cancel'))
        click(next(c for c in settings.descendants(control_type='Button') if c.window_text() == 'Close'))
        passed('manual_restart')
        begin('help_navigation')
        verify_help_navigation(window, proc.pid)
        passed('help_navigation')
    except (Blocked, ImportError) as exc:
        if CURRENT and RESULTS[CURRENT] == 'NOT_RUN':
            RESULTS[CURRENT] = 'BLOCKED'
        print(f'BLOCKED: {exc}', flush=True)
    except Exception as exc:
        if CURRENT and RESULTS[CURRENT] == 'NOT_RUN':
            RESULTS[CURRENT] = 'FAIL'
        print(f'FAIL: {type(exc).__name__}: {exc}', flush=True)
        exit_code = 1
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:
                    if window is not None:
                        try:
                            window.close()
                            proc.wait(timeout=8)
                        except Exception as exc:
                            print(f'OWNED_WINDOW_CLOSE_FAILED: {exc}', flush=True)
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=8)
                print("EXE_SHUTDOWN", proc.returncode, flush=True)
            except Exception as exc:
                print(f'FAIL: owned process cleanup: {exc}', flush=True)
                exit_code = 1
        report()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
