"""Independent portable EXE restart checks; never uses real user preferences."""
import argparse
import json
import os
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

from verify_portable import click, control, modal


def choose(combo, text, pid):
    import win32api
    import win32con
    import win32gui
    from pywinauto import Desktop

    combo.expand()
    item = next(c for w in Desktop(backend='uia').windows(process=pid)
                for c in w.descendants(control_type='ListItem') if c.window_text() == text)
    r = item.rectangle()
    point = (r.left + r.width() // 2, r.top + r.height() // 2)
    import win32process
    hwnd = win32gui.WindowFromPoint(point)
    assert win32process.GetWindowThreadProcessId(hwnd)[1] == pid
    pos = win32api.MAKELONG(*win32gui.ScreenToClient(hwnd, point))
    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, pos)
    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONUP, 0, pos)
    time.sleep(.3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True, help='Exact portable ZIP to verify')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Verification requires Python assertions; disable optimized mode')
    from pywinauto import Desktop

    with tempfile.TemporaryDirectory(prefix='coordmaster-persistence-') as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(args.archive.resolve()) as z:
            assert z.testzip() is None
            z.extractall(root / 'app')
        exe = root / 'app/CoordMaster/CoordMaster.exe'
        env = dict(os.environ, COORDMASTER_CONFIG_DIR=str(root / 'config'))
        legacy = root / 'language.json'
        legacy.write_text('{"language":"en"}', encoding='utf-8')
        for run in range(3):
            p = subprocess.Popen([str(exe)], cwd=root, env=env)
            try:
                w = Desktop(backend='uia').window(title='CoordMaster', process=p.pid)
                w.wait('visible', timeout=30)
                click(control(w, 'settingsNavigation', 'Button'))
                s = modal(p.pid, 'Settings' if run != 2 else '设置')
                combos = s.descendants(control_type='ComboBox')
                if run == 1:
                    assert combos[1].selected_text() == 'Dark'
                if run == 2:
                    assert combos[1].selected_text() == '浅色'
                if run < 2:
                    choose(combos[1], 'Dark' if run == 0 else 'Light', p.pid)
                # AppliedProjectionDialog intentionally starts a new session draft.
                projection_caption = 'Projection parameters…' if run != 2 else '投影参数…'
                click(next(c for c in s.descendants(control_type='Button')
                           if c.window_text() == projection_caption))
                projection = modal(p.pid, 'Projection CRS' if run != 2 else '投影 CRS')
                zone = control(projection, 'projectionZone')
                assert float(zone.iface_value.CurrentValue) == 50
                if run == 0:
                    zone.iface_value.SetValue('51')
                    click(control(projection, 'applyProjection', 'Button'))
                else:
                    projection.close()
                print('PROJECTION_SESSION_DEFAULT_PASS', run, flush=True)
                caption = 'Datum transformation parameters…' if run != 2 else '基准转换参数…'
                button = next(c for c in s.descendants(control_type='Button')
                              if c.window_text() == caption)
                click(button)
                d = modal(p.pid, 'Manual Helmert' if run != 2 else '手动 Helmert')
                for i, key in enumerate(('dx', 'dy', 'dz', 'rx', 'ry', 'rz', 's'), 1):
                    field = control(d, 'manual_' + key)
                    edits = field.descendants(control_type='Edit')
                    e = edits[0] if edits else field
                    if run == 0:
                        if edits:
                            e.set_edit_text(str(i))
                        else:
                            e.iface_value.SetValue(str(i))
                    else:
                        assert float(e.iface_value.CurrentValue) == i, key
                if run == 0:
                    click(control(d, 'applyManual', 'Button'))
                else:
                    d.close()
                if run == 1:
                    choose(combos[0], '中文', p.pid)
                s.close()
                w.close()
                assert p.wait(timeout=10) == 0
                assert legacy.read_text(encoding='utf-8') == '{"language":"en"}'
                print('RESTART_PASS', run, flush=True)
            finally:
                if p.poll() is None:
                    p.terminate()
                    p.wait(timeout=10)
        saved = json.loads((root / 'config/manual_operation.json').read_text())
        assert [saved[k] for k in ('dx', 'dy', 'dz', 'rx', 'ry', 'rz', 's')] == list(range(1, 8))
        print('LEGACY_PRESERVED_AND_SEVEN_PARAMETERS_PASS', flush=True)


if __name__ == '__main__':
    main()
