<p align="center">
  <img src="./assets/readme/hero.svg" width="100%"
       alt="CoordMaster — interactive desktop coordinate conversion between geodetic, ECEF, and projected-plane CRS">
</p>

<p align="center">
  <a href="https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml"><img src="https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/PySide6-6.6%2B-green" alt="PySide6 6.6+">
  <img src="https://img.shields.io/badge/pyproj-3.0%2B-orange" alt="pyproj 3.0+">
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">中文</a>
</p>

---

CoordMaster is a small desktop survey/GIS helper: pick a source and target coordinate reference system, convert coordinates, and inspect the result in a PySide6 shell. Transformations are powered by **[pyproj](https://pyproj4.github.io/pyproj/stable/)** (the Python bindings to PROJ), and every geometry path is checked against a PROJ oracle at 1 m tolerance.

> Accuracy note — intended for interactive, local productivity. Validate critical survey results against certified software when required.

## Preview

<p align="center">
  <img src="docs/screenshots/preview.png" alt="CoordMaster main window showing source/target CRS selectors and conversion output">
</p>

## Conversion capabilities

Six primary paths plus two utility parsers, all in one shell:

| # | Direction | Dim | Notes |
|---|-----------|-----|-------|
| 1 | Geodetic → ECEF | 3D | lat/lon/height → X/Y/Z Cartesian |
| 2 | ECEF → Geodetic | 3D | X/Y/Z → lat/lon/height |
| 3 | Geodetic → Projected plane | 2D | lat/lon → planar x/y |
| 4 | Projected plane → Geodetic | 2D | planar x/y → lat/lon |
| 5 | ECEF → Projected plane | 2D | drops height dimension |
| 6 | Projected plane → ECEF | 3D | uses passed-in height as Z |

**Utility parsers**

- **Decimal degrees ↔ DMS** (`39:54:43.39N` ↔ `39.912055`) with floating-point carry correction.
- General `transform_coordinates(x, y, z=None)` for any `source_crs` → `target_crs` pair via `pyproj.Transformer.from_crs(..., always_xy=True)`.

### Supported projections

- **Gauss-Krüger 3° zone** and **Gauss-Krüger 6° zone**
- **UTM** (north / south, with zone-guard validation)
- **Web Mercator — EPSG:3857**

Projection parameters persist to `projection_settings.json`. Selecting the *same* input and output coordinate kind (e.g. ECEF → ECEF) surfaces a "no need to convert" notice instead of silently doing nothing. UI combo-box text uses the hyphenated form (`Gauss-Krüger-3` / `Gauss-Krüger-6`) which the engine matches exactly.

## Architecture

```mermaid
flowchart TD
    main["main.py<br/>entrypoint + MainWindow"] --> ui["ui.py<br/>Qt widgets (Ui_COORD)"]
    main --> signals["signals.py<br/>SignalHandler + dialogs"]
    signals --> core["core.py<br/>CoordinateConverterCore"]
    signals -.reads/writes.-> cfg[("projection_settings.json")]
    core --> pyproj["pyproj / PROJ<br/>CRS transforms"]
    ui_src["ui.ui<br/>Qt Designer source"] -.generates.-> ui
```

The layering keeps responsibilities clean:

- **`ui.ui`** — Qt Designer source; generates `ui.py`.
- **`ui.py`** — generated widget tree (`Ui_COORD`), no business logic.
- **`signals.py`** — `SignalHandler` wires user actions to conversions; hosts projection dialogs and JSON persistence.
- **`core.py`** — `CoordinateConverterCore`: a pure conversion engine atop pyproj.
- **`main.py`** — assembles the `QMainWindow` and runs the Qt event loop.

## Install / run

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt   # or: uv sync
python main.py
```

Test:

```bash
pytest tests/     # 67 tests, ~0.4 s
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
