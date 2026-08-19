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

import i18n  # noqa: E402 — force English UI before show


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs/screenshots/preview.png")
    out.parent.mkdir(parents=True, exist_ok=True)

    app = QApplication.instance() or QApplication(sys.argv)
    import main as main_mod

    win = main_mod.MainWindow()
    i18n.apply_language(win.ui, "en")
    win.show()

    # Let the event loop run for a moment so the dock canvas paints,
    # then grab + quit. 600 ms is enough for layout + one paint pass.
    def _capture():
        win.raise_()
        win.activateWindow()
        # Grab the whole window (incl. title bar) via the screen.
        screen = app.primaryScreen()
        gap = screen.grabWindow(win.winId())
        gap.save(str(out), "png")
        print(f"saved {out} ({gap.width()}x{gap.height()})")
        app.quit()

    QTimer.singleShot(600, _capture)
    # Hard safety timeout in case grabWindow hangs.
    QTimer.singleShot(3000, app.quit)
    app.exec()


if __name__ == "__main__":
    main()
