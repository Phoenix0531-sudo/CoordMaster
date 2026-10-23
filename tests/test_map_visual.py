"""Map presentation keeps geographic data intact."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from map_preview import _MapCanvas


@pytest.fixture
def qapp():
    return QApplication.instance() or QApplication([])


def test_coincident_labels_merge(qapp):
    canvas = _MapCanvas()
    points = [(116.4, 39.9, 'Input point', '#0969DA'),
              (116.400001, 39.900001, 'Output point', '#CF222E')]
    canvas.set_points(points)
    assert canvas.visible_points() == points
    assert len(canvas.display_points()) == 1
    assert canvas.display_points()[0][2] == 'Input point / Output point'
    canvas.set_points(points + [(-100, -40, 'Other', '#0969DA')])
    assert len(canvas.display_points()) == 2


def test_theme_canvas_render(qapp, monkeypatch):
    canvas = _MapCanvas()
    hints = QApplication.styleHints()
    previous = hints.colorScheme()
    try:
        for scheme, color in [(Qt.ColorScheme.Dark, '#24272e'),
                              (Qt.ColorScheme.Light, '#fbfcfd')]:
            # The offscreen platform does not implement OS color-scheme changes.
            monkeypatch.setattr(hints, 'colorScheme', lambda: scheme)
            canvas.grab()
            assert canvas._bg.name() == color
    finally:
        hints.setColorScheme(previous)
