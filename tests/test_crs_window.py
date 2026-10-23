"""Internal Qt checks, not native desktop visual acceptance."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QBoxLayout

from main import MainWindow


def test_crs_conversion_invalidates_on_edit():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.ui.lineEdit_6.setText("0")
        window.ui.lineEdit_7.setText("0")
        window.ui.lineEdit_8.setText("0")
        window._convert_crs()
        assert window.ui.lineEdit_12.text() == "6378137.0000"
        assert window.ui.copyResult.isEnabled()
        window.ui.lineEdit_6.setText("1")
        assert not window.ui.lineEdit_12.text()
        assert not window.ui.copyResult.isEnabled()
        window.resize(600, 800)
        window.show()
        app.processEvents()
        assert window.ui.coordinateColumns.direction() == QBoxLayout.TopToBottom
        window.target_crs = "EPSG:32650"
        window._sync_crs()
        window.ui.lineEdit_6.setText("0")
        window.ui.lineEdit_7.setText("117")
        window.ui.lineEdit_8.setText("42")
        window._convert_crs()
        assert window.ui.projectedHeight.text() == "42.0000"
        window._copy_result()
        assert app.clipboard().text().split("\t") == ["500000.0000", "0.0000", "42.0000"]
        window.ui.lineEdit_8.clear()
        window._convert_crs()
        assert window.ui.projectedHeight.text() == ""
    finally:
        window.close()


def test_batch_column_mapping(tmp_path, monkeypatch):
    from batch_dialog import BatchDialog, QMessageBox
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.target_crs = "EPSG:32650"
    dialog = BatchDialog(window.signals, window)
    source, output = tmp_path / "source.csv", tmp_path / "output.csv"
    source.write_text("id,lon,h,lat\nA,117,42,0\n", encoding="utf-8")
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    try:
        dialog.input_path_edit.setText(str(source))
        dialog.output_path_edit.setText(str(output))
        assert dialog.preview.rowCount() == 2
        assert tuple(combo.currentData() for combo in dialog.column_combos) == (3, 1, 2)
        dialog._run()
        locked = (dialog.input_path_edit, dialog.output_path_edit,
                  dialog.source_crs_button, dialog.target_crs_button,
                  dialog.pick_input_button, dialog.pick_output_button,
                  dialog.header_check, dialog.output_mode, *dialog.column_combos)
        assert all(not widget.isEnabled() for widget in locked)
        assert dialog.worker.wait(5000)
        app.processEvents()
        assert all(widget.isEnabled() for widget in locked)
        assert output.read_text().splitlines() == [
            'id,lon,h,lat,result_E,result_N,result_h,conversion_status,conversion_error',
            'A,117,42,0,500000.000000,0.000000,42.000000,ok,']
    finally:
        if hasattr(dialog, "worker"):
            dialog.worker.requestInterruption()
            dialog.worker.wait(5000)
        dialog.close()
        window.close()


def test_crs_picker_numeric_search():
    from crs_dialog import CrsDialog
    app = QApplication.instance() or QApplication([])
    dialog = CrsDialog()
    try:
        dialog.search.setText("32650")
        dialog.find_crs()
        assert dialog.results.count() == 1
        assert "UTM zone 50N" in dialog.results.item(0).text()
        assert dialog._catalog is None
        dialog.search.setText("WGS 84 / UTM zone 50N")
        dialog.find_crs()
        assert dialog.results.count() > 0
        assert "UTM zone 50N" in dialog.results.item(0).text()
        dialog.search.setText("not-a-valid-crs-definition-xyz")
        dialog.find_crs()
        assert dialog.results.count() == 0
        app.processEvents()
    finally:
        dialog.close()
