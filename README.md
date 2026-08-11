<p align="center">
  <img src="logos/export/logo-256.png" alt="CoordMaster logo" width="120" />
</p>

# CoordMaster

**Desktop coordinate conversion — PySide6 UI + pyproj transforms for everyday CRS work.**

[English](README.md) | [中文](README.zh-CN.md)

[![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6-6.6%2B-green)](https://www.qt.io/)

CoordMaster is a small desktop survey/GIS helper: pick a source/target coordinate reference system, convert coordinates, and inspect results in a PySide6 shell. Transformations are powered by **[pyproj](https://pyproj4.github.io/pyproj/stable/)** (the Python bindings to PROJ).

> Accuracy note: intended for interactive, local productivity. Validate critical survey results against certified software when required.

## Preview

![CoordMaster](docs/screenshots/preview.png)

## Conversion capabilities

| # | Direction | Dimension | Notes |
|---|-----------|-----------|-------|
| 1 | Geodetic → ECEF | 3D | lat/lon/height → X/Y/Z Cartesian |
| 2 | ECEF → Geodetic | 3D | X/Y/Z → lat/lon/height |
| 3 | Geodetic → Projected plane | 2D | lat/lon → planar x/y |
| 4 | Projected plane → Geodetic | 2D | planar x/y → lat/lon |
| 5 | ECEF → Projected plane | 2D | drops height dimension |
| 6 | Projected plane → ECEF | 3D | uses passed-in height as Z |

Plus two utility parsers:
- **Decimal degrees ↔ DMS** (`39:54:43.39N` ↔ `39.912055`) with floating-point carry correction.
- A general `transform_coordinates(x, y, z=None)` for any `source_crs` → `target_crs` pair through `pyproj.Transformer.from_crs(..., always_xy=True)`.

### Supported projections

- **Gauss-Krüger 3° zone**
- **Gauss-Krüger 6° zone**
- **UTM**
- **Web Mercator — EPSG:3857**

Projection parameters persist to `projection_settings.json`.

> **Note** — selecting the *same* input and output coordinate kind (e.g. ECEF → ECEF) is treated as a no-op and surfaces a "no need to convert" message box rather than silently switching panels.

UI combo-box text uses the hyphenated form (`Gauss-Krüger-3` / `Gauss-Krüger-6`) which the conversion engine matches exactly — the dashed and spaced variants are the same projection.

## Architecture

```mermaid
flowchart TD
    main["main.py<br/>entrypoint"] --> window["window.py<br/>MainWindow"]
    window --> ui["ui.py<br/>Qt widgets (Ui_COORD)"]
    window --> signals["signals.py<br/>SignalHandler + dialogs"]
    signals --> core["core.py<br/>CoordinateConverterCore"]
    signals -.reads/writes.-> cfg[("projection_settings.json")]
    core --> pyproj["pyproj / PROJ<br/>CRS transforms"]
    ui.ui["ui.ui<br/>Qt Designer source"] -.generates.-> ui
```

Layering follows a clear separation:

- **`ui.ui`** — Qt Designer source; generates `ui.py`.
- **`ui.py`** — generated widget tree (`Ui_COORD`), no business logic.
- **`signals.py`** — `SignalHandler` wires user actions to conversions; hosts projection-selection dialogs and JSON persistence.
- **`core.py`** — `CoordinateConverterCore`: the pure conversion engine on top of pyproj.
- **`window.py` / `main.py`** — assemble the `QMainWindow` and start the Qt event loop.

## Install / run

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt   # or: uv sync
python main.py
pytest tests/
```

Requires Python ≥ 3.10, PySide6 ≥ 6.6, pyproj ≥ 3.0.

### Docker (build verification only)

The GUI needs a native display, so the image only verifies imports:

```bash
docker build -t coordmaster .
docker run --rm coordmaster python -c "from core import CoordinateConverterCore; print('CoordMaster imports OK')"
```

## Scope

- **In:** interactive CRS conversion, batch coordinate inspection, local productivity.
- **Out:** certified cadastral/geodetic production — re-validate critical results with licensed software.

## License

MIT. See [LICENSE](LICENSE).
