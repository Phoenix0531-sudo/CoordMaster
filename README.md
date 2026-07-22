# CoordMaster

**Desktop coordinate converter (PySide6 + PROJ/pyproj)**

[English](README.md) | [中文](README.zh-CN.md)

![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)

CoordMaster is a **small desktop utility** for survey-style coordinate conversion: decimal degrees ↔ DMS, and common geodetic / projected transforms via **pyproj** (PROJ).

Built for quick interactive use on Windows; core math lives in `core.py` so it can be unit-tested without the GUI.

## Why this exists

Field notes and GIS tools constantly switch between DMS, decimal degrees, and projected CRS. A focused converter with a fixed UI is faster than opening a full GIS stack for one-off transforms.

## Features

- Decimal ↔ DMS for latitude / longitude (with overflow-safe seconds formatting)
- PROJ-backed transforms through `pyproj.Transformer` (settings in `projection_settings.json`)
- PySide6 UI wired through `signals.py` (generated UI class in `ui.py`)

## Install

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
```

Dependencies: `PySide6`, `pyproj`.

## Usage

```bash
python main.py
```

Core API (no GUI):

```python
from core import CoordinateConverterCore

c = CoordinateConverterCore()
print(c.convert_decimal_to_dms(39.912053, "lat"))
print(c.convert_dms_to_decimal("31:13:49.44N"))
```

## Tests

```bash
pytest tests/
```

Covers DMS conversion and validation paths used by the UI.

## Project layout

```
main.py                 # QApplication + MainWindow
core.py                 # CoordinateConverterCore
signals.py              # UI event wiring
ui.py / window.py       # Qt UI
projection_settings.json
tests/test_dms.py
```

## What this is not

- Not a full GIS desktop (no layers, basemaps, or batch shapefile pipeline)
- Not a web service

## License

MIT. Free for commercial use with attribution. See [LICENSE](LICENSE).
