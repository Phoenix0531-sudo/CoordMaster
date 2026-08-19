<p align="center">
  <img src="./assets/readme/hero.svg" width="100%"
       alt="CoordMaster — desktop coordinate conversion, PySide6 + pyproj">
</p>

<p align="center">
  <a href="https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml"><img src="https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/Phoenix0531-sudo/CoordMaster/releases/latest"><img src="https://img.shields.io/github/v/release/Phoenix0531-sudo/CoordMaster?color=blue&label=release" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python 3.10+">
  <!-- test count is maintained manually at release time; update the number when you ship a release -->
  <img src="https://img.shields.io/badge/tests-159%20passed-brightgreen" alt="tests: 159 passed">
  <img src="https://raw.githubusercontent.com/Phoenix0531-sudo/CoordMaster/master/assets/readme/coverage.svg" alt="coverage">
  <img src="https://img.shields.io/badge/PySide6-6.6%2B-green" alt="PySide6 6.6+">
  <img src="https://img.shields.io/badge/pyproj-3.0%2B-orange" alt="pyproj 3.0+">
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">中文</a>
</p>

---

A small desktop survey/GIS helper: pick a source and target coordinate reference system, convert coordinates, and inspect the result in a PySide6 shell. Transformations run through **[pyproj](https://pyproj4.github.io/pyproj/stable/)** (the Python bindings to PROJ) and every geometry path is checked against a PROJ oracle at 1 m tolerance.

> Accuracy note — intended for interactive, local productivity. Validate critical survey results against certified software when required.

## Preview & proof

The app shell, alongside a real conversion verified against the pyproj oracle:

<table align="center" role="presentation"><tr>
<td width="60%" align="center" valign="middle"><img src="docs/screenshots/preview.png" alt="CoordMaster main window showing source/target CRS selectors and conversion output" width="100%"></td>
<td width="40%" align="center" valign="middle"><img src="./assets/readme/proof.svg" alt="CoordMaster numeric proof: a Beijing geodetic sample converted to ECEF matches the pyproj oracle at 0 m difference" width="100%"></td>
</tr></table>

**Verified point (Beijing sample, WGS84):** geodetic `39.912055°N · 116.404167°E · h=50 m` → ECEF `X=−2,178,657.08 m · Y=4,388,876.23 m · Z=4,069,505.75 m` — a `Δ=0 m` match with the pyproj oracle. All six paths and projections are exercised by 159 tests in `tests/`.

## Six conversion paths

<p align="center">
  <img src="./assets/readme/paths.svg" width="100%"
       alt="Six directed paths between the three coordinate kinds: geodetic ⇄ ECEF, geodetic ⇄ projected plane, ECEF ⇄ projected plane">
</p>

| # | Direction | Dim | Notes |
| --- | ----------- | ----- | ------- |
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
- **Custom CRS** — type any EPSG code (`EPSG:4326`, `EPSG:4490`), a full PROJ string (`+proj=utm +zone=50 +south`), or WKT. A **Validate** button asks PROJ to parse it once before you save, so typos surface immediately instead of during conversion.

Projection parameters persist to `projection_settings.json`. Selecting the *same* input and output coordinate kind (e.g. ECEF → ECEF) surfaces a "no need to convert" notice instead of silently doing nothing. UI combo-box text uses the hyphenated form (`Gauss-Krüger-3` / `Gauss-Krüger-6`) which the engine matches exactly. Custom CRS bypasses the hyphenated-name chain — the dialog passes the raw EPSG/PROJ string verbatim to the engine, exposing `core.py`'s already-CRS-agnostic support without changing `ui.py` (which is Qt Designer generated).

## Batch CSV

**File → Batch CSV Convert…** opens a dialog that converts a three-column CSV of decimal coordinates without touching the single-point panel. The dispatcher (`core.convert_point`) routes each row by `(src_kind, tgt_kind)` to the same six atomic `pyproj` transforms the GUI uses — no second code path. Source / target kind, ellipsoid, and projection are chosen inside the dialog (independent of the main-panel comboboxes), so a long-running batch doesn't fight your single-point selection. Header rows (`lat/lon/h`, `x/y/z`, case-insensitive) and malformed / empty rows are skipped and reported; the progress bar tracks row count. Plane targets write two columns (no height), ECEF / Geodetic targets write three.

## Datum (7-parameter Helmert)

**File → Datum Transform Params…** lets you set 7-parameter Helmert (+`towgs84`) values for each ellipsoid (WGS84 / CGCS2000 / Beijing54 / Xian80). Defaults are `0,0,0,0,0,0,0` (identity to WGS84 — same as the old implicit behaviour). Pasting a region's official published params activates a real A → WGS84 → B datum shift whenever the source and target ellipsoids differ. A Validate button pre-checks the constructed CRS against PROJ before save; settings persist to `datum_transforms.json` so the next session resumes in place. Parameters that are user-overridable across all four ellipsoids (including WGS84, which previously couldn't be customized because of the hardcoded `+datum=WGS84` short form).

## Map preview (offline)

**File → Map Preview…** opens a QPainter-drawn world longitude/latitude grid that plots the most recently converted geodetic point(s) at their true geographic position. Zero network, zero new pip dependency, fully runnable under `QT_QPA_PLATFORM=offscreen` in CI. **Since v0.4.0 the same canvas is also embedded as a permanent dock panel on the right side of the main window** (`File → Map Panel` toggles show/hide); every successful conversion auto-refreshes the embedded panel, so the latest input (blue) / output (red) geodetic point is plotted immediately without opening any dialog. The input-side point (blue) is captured when the single-point source page is geodetic; the output-side point (red) is captured on any conversion whose target is geodetic — so ECEF → geodetic and plane → geodetic still show where the answer lives on Earth. **Hovering** the canvas live-reports the cursor's (lon, lat) in the status area; **clicking** also reverse-maps the pixel to a (lon, lat) and fills the manual-entry fields. Manual / click points can be stacked on top of captured conversion points. Out-of-range points are clipped, and the canvas coordinate math runs in float for a sub-pixel-accurate round-trip.

## CLI (headless)

`cli.py` is a standalone, **PySide6-free** headless converter that reuses `core.py`'s CRS builders so the off-GUI path uses the same geometry math as the desktop app, without importing any Qt module. Single-point conversions cover all six paths (geodetic / ECEF / plane ↔ geodetic / ECEF / plane); batch CSV mode mirrors the `core.convert_point` dispatcher used by the GUI batch dialog. Same-kind conversions raise a clear `ValueError` instead of silently returning the input. Run it without launching the GUI:

```bash
python cli.py single --src-ellipsoid WGS84 --src-kind geodetic \
                   --tgt-ellipsoid WGS84 --tgt-kind ecef \
                   --lat 39.912055 --lon 116.404167 --h 50
python cli.py batch --src-ellipsoid WGS84 --src-kind geodetic \
                   --tgt-ellipsoid WGS84 --tgt-kind plane \
                   --input pts.csv --output out.csv
```

Run `python cli.py --help` for the full option list (both subcommands, `single` and `batch`, accept `--help`).

## i18n (EN / ZH)

**Settings → Language/Language** adds a checkable submenu with **English** and **中文** entries that flip every ui.py label, menu title, combo item, button, and the programmatically-injected menu actions / labels at runtime — without editing the Qt Designer generated `ui.py`. The engine mirrors `retranslateUi` 1:1 with two string tables. The choice persists to `language.json` so the next launch resumes in place. Default is **中文** (the project ships Chinese-first); English is an explicit opt-in. Useful for international users and for scripting the GUI in either locale.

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
pytest tests/     # 159 tests, ~0.8 s (coverage gated at 85% in CI)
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
