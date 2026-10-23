"""Regression: styled NoButtons spin boxes must retain a visible editor."""
from PySide6.QtWidgets import QApplication

from datum_dialog import ManualOperationDialog


def test_manual_editors_remain_wide(monkeypatch, tmp_path):
    # Other GUI tests reload main; resolve its current class at execution time.
    from main import MainWindow

    monkeypatch.setenv('COORDMASTER_CONFIG_DIR', str(tmp_path))
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        for theme in (1, 2):
            window._apply_theme(theme)
            dialog = ManualOperationDialog(window)
            dialog.show()
            app.processEvents()
            for index, spin in enumerate(dialog.spins.values()):
                spin.setValue(index)
                spin.setFocus()
                app.processEvents()
                editor = spin.lineEdit()
                assert editor.width() >= editor.fontMetrics().horizontalAdvance(spin.text())
                assert editor.text() == spin.text()
                spin.setEnabled(False)
                app.processEvents()
                assert editor.width() > 100
            dialog.close()
    finally:
        window.close()
