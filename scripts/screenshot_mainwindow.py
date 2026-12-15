# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Capture a real Qt-rendered screenshot of CoordMaster windows.

Launches MainWindow, waits for layouts to settle, then renders the target
QWidget to a PNG. This avoids stale desktop pixel captures in remote sessions.

Usage:
    python scripts/screenshot_mainwindow.py [output] [zh|en] [theme] [width] [height] [mode]

Modes: main, settings, batch, batch-loaded, crs, helmert, help, map, about.
"""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer  # type: ignore
from PySide6.QtWidgets import QApplication  # type: ignore

# Use the checked-out source tree even when this script is launched from its
# scripts/ directory or an editable environment with a fixed module manifest.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import i18n  # noqa: E402


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs/screenshots/preview.png")
    language = sys.argv[2] if len(sys.argv) > 2 else "zh"
    theme = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    width = int(sys.argv[4]) if len(sys.argv) > 4 else 960
    height = int(sys.argv[5]) if len(sys.argv) > 5 else 700
    mode = sys.argv[6] if len(sys.argv) > 6 else "main"
    out.parent.mkdir(parents=True, exist_ok=True)

    app = QApplication.instance() or QApplication(sys.argv)
    if app.platformName() == 'offscreen' and sys.platform == 'win32':
        from PySide6.QtGui import QFontDatabase
        fonts = Path(os.environ['WINDIR']) / 'Fonts'
        for filename in ('segoeui.ttf', 'seguisb.ttf', 'seguisym.ttf', 'msyh.ttc', 'msyhbd.ttc'):
            font_path = fonts / filename
            if font_path.is_file():
                QFontDatabase.addApplicationFont(str(font_path))
    from PySide6.QtWidgets import QStyleFactory
    if "windows11" in QStyleFactory.keys():
        app.setStyle("windows11")
    import main as main_mod

    win = main_mod.MainWindow()
    win._apply_theme(theme)
    app.processEvents()
    if theme == 2:
        from PySide6.QtCore import Qt
        if app.styleHints().colorScheme() != Qt.ColorScheme.Dark:
            print('Dark appearance was requested but the platform did not report Dark.', file=sys.stderr)
    win.signals._current_lang = language
    i18n.apply_language(win.ui, language)
    win._apply_product_language()
    win.resize(width, height)
    win.show()
    extra_window = None
    if mode == "settings":
        QTimer.singleShot(80, win._settings)
    elif mode in ("batch", "batch-loaded"):
        from batch_dialog import BatchDialog
        extra_window = BatchDialog(win.signals, win)
        if mode == "batch-loaded":
            sample = out.parent / "preview-sample.csv"
            if not sample.exists():
                sample.write_text("id,lon,h,lat\nA,117,42,0\nB,116.4,50,39.9\n", encoding="utf-8")
            extra_window.input_path_edit.setText(str(sample.resolve()))
        extra_window.show()
    elif mode == "crs":
        from crs_dialog import CrsDialog
        extra_window = CrsDialog(win.source_crs, language, win)
        extra_window.show()
    elif mode == "helmert":
        from datum_dialog import ManualOperationDialog
        extra_window = ManualOperationDialog(win)
        extra_window.show()
    elif mode == "map":
        win.signals.map_toggle_action.trigger()
    elif mode in ("help", "about"):
        win._about()
        extra_window = win._help_dialog
        if mode == "about":
            QTimer.singleShot(80, extra_window._show_about)

    # Let the event loop run for a moment so the dock canvas paints,
    # then render the target widget directly. Capturing desktop pixels through
    # QScreen.grabWindow can give a stale or vertically shifted image on a
    # locked/remote Windows session, particularly at narrow window sizes.
    def _capture():
        target = app.activeModalWidget() or extra_window or win
        if target is not win:
            target.resize(min(width, target.width()), min(height, target.height()))
            app.processEvents()
        target.raise_()
        target.activateWindow()
        gap = target.grab()
        gap.save(str(out), "png")
        print(f"saved {out} ({gap.width()}x{gap.height()})")
        app.quit()

    QTimer.singleShot(600, _capture)
    # Hard safety timeout in case grabWindow hangs.
    QTimer.singleShot(3000, app.quit)
    app.exec()


if __name__ == "__main__":
    main()
