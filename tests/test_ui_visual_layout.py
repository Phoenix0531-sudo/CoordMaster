"""Regression checks for the desktop workspace's responsive visual hierarchy."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QBoxLayout, QPushButton, QScrollArea

from datum_dialog import ManualOperationDialog
from main import MainWindow


def test_compact_helmert_keeps_actions_visible_while_parameters_scroll():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(640, 560)
    dialog = ManualOperationDialog(window)
    try:
        dialog.show()
        app.processEvents()

        parameters = dialog.findChild(QScrollArea)
        assert parameters.verticalScrollBar().maximum() > 0
        apply = dialog.findChild(QPushButton, 'applyManual')
        position = apply.mapTo(dialog, QPoint(0, 0))
        assert dialog.rect().contains(position + QPoint(apply.width() - 1, apply.height() - 1))
        parameters.ensureWidgetVisible(dialog.spins['s'])
        assert parameters.verticalScrollBar().value() > 0
        assert apply.mapTo(dialog, QPoint(0, 0)) == position
    finally:
        dialog.close()
        window.close()


def test_header_and_content_share_alignment_on_wide_display():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.resize(1280, 900)
        window.show()
        app.processEvents()

        brand_x = window.ui.workspaceTitle.mapTo(window, QPoint(0, 0)).x()
        content_x = window.ui.crsSectionTitle.mapTo(window, QPoint(0, 0)).x()
        assert abs(brand_x - content_x) <= 12
        assert window.ui.workspaceTitle.text() == "CoordMaster"
        assert window.headerSubtitle.text()
        assert window.ui.input_origin.minimumHeight() >= 230
        assert window.ui.output_target.minimumHeight() >= 230
        # The footer's mode indicator is a compact badge, not an empty full-width field.
        assert window.manual_status.width() < window.width() // 2
    finally:
        window.close()


def test_narrow_layout_keeps_footer_actions_visible():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.resize(640, 800)
        window.show()
        app.processEvents()

        assert window.ui.navigationRow.direction() == QBoxLayout.TopToBottom
        assert window.ui.coordinateColumns.direction() == QBoxLayout.TopToBottom
        assert window.workspace_scroll.widget().width() <= window.width()
        for button in (window.ui.pushButton, window.ui.copyResult):
            left = button.mapTo(window, QPoint(0, 0)).x()
            assert 0 <= left
            assert left + button.width() <= window.width()
            assert button.height() >= 40
    finally:
        window.close()


def test_narrow_crs_and_loaded_batch_layout(tmp_path):
    from batch_dialog import BatchDialog
    from crs_dialog import CrsDialog

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    picker = CrsDialog(parent=window)
    batch = BatchDialog(window.signals, window)
    try:
        window.resize(960, 1040)
        window.show()
        picker.resize(700, 650)
        picker.show()
        source = tmp_path / 'sample.csv'
        source.write_text('id,lon,h,lat\nA,117,42,0\nB,116.4,50,39.9\n', encoding='utf-8')
        batch.input_path_edit.setText(str(source))
        batch.show()
        app.processEvents()
        assert picker.splitter.orientation() == Qt.Vertical
        assert picker.results.horizontalScrollBar().maximum() == 0
        assert batch.preview.rowCount() == 3
        assert batch.preview.height() >= 170
        visible = batch.preview.mapTo(batch, QPoint(0, 0)).y()
        assert visible + batch.preview.rowHeight(0) * 2 < batch.progress.mapTo(batch, QPoint(0, 0)).y()
    finally:
        picker.close()
        batch.close()
        window.close()


def test_navigation_and_crs_details_buttons_have_visible_outlines():
    """Outlined actions must keep their borders even before mouse hover."""
    from crs_dialog import CrsDialog

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    dialog = None
    try:
        window.resize(1100, 780)
        window.show()
        app.processEvents()

        for name in ("batchNavigation", "mapNavigation",
                     "settingsNavigation", "helpNavigation"):
            button = getattr(window.ui, name)
            pixels = button.grab().toImage()
            middle = pixels.height() // 2
            # Pixel 0 hits the straight part of the border; pixel 2 is the
            # button's background. Transparent borders make these equal.
            assert pixels.pixelColor(0, middle) != pixels.pixelColor(2, middle), name

        dialog = CrsDialog(window.source_crs, "zh", window)
        dialog.show()
        app.processEvents()
        pixels = dialog.definition_toggle.grab().toImage()
        middle = pixels.height() // 2
        assert pixels.pixelColor(0, middle) != pixels.pixelColor(2, middle)
    finally:
        if dialog is not None:
            dialog.close()
        window.close()
