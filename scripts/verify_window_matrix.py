"""Supplemental Windows EXE layout checks against the existing portable ZIP."""
import argparse
import ctypes
import os
import subprocess
import tempfile
import time
import zipfile
from ctypes import wintypes
from pathlib import Path

from verify_portable import clean_capture, click, control, modal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True, help='Exact portable ZIP to verify')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Verification requires Python assertions; disable optimized mode')
    from pywinauto import Desktop

    user = ctypes.windll.user32
    user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user.ShowWindow.restype = wintypes.BOOL
    user.IsZoomed.argtypes = [wintypes.HWND]
    user.IsZoomed.restype = wintypes.BOOL
    user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    evidence = Path(tempfile.mkdtemp(prefix='coordmaster-matrix-evidence-'))
    print('ISOLATED_EVIDENCE_DIR', evidence, flush=True)
    with tempfile.TemporaryDirectory(prefix='coordmaster-matrix-') as temp:
        with zipfile.ZipFile(args.archive.resolve()) as archive:
            assert archive.testzip() is None
            archive.extractall(temp)
        exe = Path(temp) / 'CoordMaster' / 'CoordMaster.exe'
        env = dict(os.environ, COORDMASTER_CONFIG_DIR=str(Path(temp) / 'preferences'),
                   QT_SCALE_FACTOR='1')
        proc = subprocess.Popen([str(exe)], cwd=temp, env=env)
        window = Desktop(backend='uia').window(process=proc.pid, title='CoordMaster')
        try:
            window.wait('visible', timeout=30)
            user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                         wintypes.WPARAM, wintypes.LPARAM]
            user.SendMessageW.restype = ctypes.c_ssize_t
            user.GetClassLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
            user.GetClassLongPtrW.restype = ctypes.c_ssize_t
            for kind, class_index in [(0, -34), (1, -14)]:
                handle = user.SendMessageW(window.handle, 0x007F, kind, 0)
                handle = handle or user.GetClassLongPtrW(window.handle, class_index)
                assert handle, ('Missing live small/large window icon', kind)
                print('LIVE_WINDOW_ICON_HANDLE', kind, bool(handle), flush=True)
            for name, value in [('lineEdit_6', '39.9'), ('lineEdit_7', '116.4'), ('lineEdit_8', '50')]:
                control(window, name, 'Edit').set_edit_text(value)
            click(control(window, 'pushButton', 'Button'))
            previous_english = False
            for label, maximized, english, dark in [
                ('maximized-zh-light', True, False, False),
                ('halfscreen-zh-light', False, False, False),
                ('maximized-en-dark', True, True, True),
                ('halfscreen-en-dark', False, True, True),
                ('narrow-en-dark', False, True, True),
            ]:
                click(control(window, 'settingsNavigation', 'Button'))
                settings = modal(proc.pid, 'Settings' if previous_english else '设置')
                combos = settings.descendants(control_type='ComboBox')
                if english != previous_english:
                    combos[0].select('English' if english else '简体中文')
                previous_english = english
                combos[1].select(('Dark' if dark else 'Light') if english else ('深色' if dark else '浅色'))
                click(next(b for b in settings.descendants(control_type='Button')
                           if b.window_text() in ('Close', '关闭')))
                if maximized:
                    user.ShowWindow(window.handle, 3)
                    assert user.IsZoomed(window.handle)
                else:
                    user.ShowWindow(window.handle, 9)
                    width, height = (624, 861) if label.startswith('narrow') else (960, 1040)
                    assert user.SetWindowPos(window.handle, None, 0, 0, width, height, 0x0014)
                time.sleep(0.6)
                before = window.rectangle()
                for opened in (True, False):
                    navigation = control(window, 'mapNavigation')
                    click(navigation)
                    # UIA Invoke is asynchronous; wait for the requested visible
                    # state, without issuing another toggle or relaxing the check.
                    deadline = time.monotonic() + 5
                    while True:
                        texts = [c.window_text() for c in window.descendants() if c.is_visible()]
                        map_status = any('coincident points' in t or '重合点' in t for t in texts)
                        if map_status == opened or time.monotonic() >= deadline:
                            break
                        time.sleep(0.1)
                    assert map_status == opened, (opened, texts)
                    assert not any('outside the display extent' in t or '部分点超出' in t for t in texts)
                    rect = window.rectangle()
                    assert rect.width() == before.width(), (before, rect)
                    for name in ('pushButton', 'copyResult', 'settingsNavigation'):
                        item = control(window, name)
                        r = item.rectangle()
                        assert item.is_visible() and r.left >= 0 and r.top >= 0
                        assert r.right <= 1920 and r.bottom <= 1040, (name, r)
                    click(control(window, 'pushButton', 'Button'))
                    assert control(window, 'copyResult').is_enabled()
                    filename = f'{label}-map-{"open" if opened else "closed"}.png'
                    clean_capture(window).save(evidence / filename)
                    print('MATRIX_PASS', filename, rect, flush=True)
            print('ZIP_CRC_PASS', flush=True)
        finally:
            if proc.poll() is None:
                window.close()
                proc.wait(timeout=10)
            print('MATRIX_SHUTDOWN', proc.returncode, flush=True)


if __name__ == '__main__':
    main()
