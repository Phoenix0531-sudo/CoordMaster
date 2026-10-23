# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Capture a real screenshot of the CoordMaster main window for README.

Launches MainWindow, shows it, waits for the Qt event loop to finish
laying out the embedded map dock + all controls, then grabs the window
pixels via QPixmap and writes PNG. Run on a machine with a real display
(or with QT_QPA_PLATFORM=offscreen — but offscreen produces a blank
window, so a real display is strongly preferred for a portfolio shot).

Usage:
    python scripts/screenshot_mainwindow.py [output_path]

Default output: docs/screenshots/preview.png
"""

import sys
from pathlib import Path

from PySide6.QtCore import QTimer  # type: ignore
from PySide6.QtWidgets import QApplication  # type: ignore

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
    from PySide6.QtWidgets import QStyleFactory
    if "windows11" in QStyleFactory.keys():
        app.setStyle("windows11")
    import main as main_mod

    win = main_mod.MainWindow()
    win._apply_theme(theme)
    win.signals._current_lang = language
    i18n.apply_language(win.ui, language)
    win._apply_product_language()
    win.resize(width, height)
    win.show()
    extra_window = None
    if mode == "settings":
        QTimer.singleShot(80, win._settings)
    elif mode == "batch":
        from batch_dialog import BatchDialog
        extra_window = BatchDialog(win.signals, win)
        extra_window.show()
    elif mode == "crs":
        from crs_dialog import CrsDialog
        extra_window = CrsDialog(win.source_crs, language, win)
        extra_window.show()

    # Let the event loop run for a moment so the dock canvas paints,
    # then grab + quit. 600 ms is enough for layout + one paint pass.
    def _capture():
        target = app.activeModalWidget() or extra_window or win
        target.raise_()
        target.activateWindow()
        screen = app.primaryScreen()
        gap = screen.grabWindow(target.winId())
        gap.save(str(out), "png")
        print(f"saved {out} ({gap.width()}x{gap.height()})")
        app.quit()

    QTimer.singleShot(600, _capture)
    # Hard safety timeout in case grabWindow hangs.
    QTimer.singleShot(3000, app.quit)
    app.exec()


if __name__ == "__main__":
    main()
