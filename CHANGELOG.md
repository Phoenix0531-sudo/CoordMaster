# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-08-15

### Added

- **Embedded map preview widget** (`map_preview.MapPreviewDock`): the offline QPainter world-graticule canvas now lives as a **permanent dock panel on the right side of the main window** — not just the existing popup dialog. Every successful `perform_conversion` auto-refreshes the dock via `SignalHandler._refresh_map_dock()`, so the most recent input (`last_input_geodetic`, blue) / output (`last_output_geodetic`, red) geodetic point is plotted at its true geographic position immediately, without opening any dialog. Zero network, zero new pip dependency, offscreen-CI friendly. Added programmatically via `QMainWindow.addDockWidget(Qt.RightDockWidgetArea, ...)` — does not touch `ui.py` (Qt Designer generated). A checkable **文件 → 嵌入地图面板** menu item toggles dock show/hide; reopening re-syncs the latest points. The main window default width grows to 900 so the dock fits beside the absolute-positioned central controls without overlap.
- 5 regression tests (`tests/test_map_dock.py`): dock attached on startup in the right dock area; `perform_conversion` geodetic→ECEF auto-plot of the blue input point; `perform_conversion` ECEF→geodetic auto-plot of the red output point; canvas still updates when the dock is hidden (better UX — re-show sees latest); checkable menu toggle hides/shows the dock.

## [0.3.1] - 2026-08-15

### Added

- README (EN + zh): new `release` badge (shields.io `github/v/release`, zero-maintenance, links to /releases/latest) and a `tests: 105 passed` badge in the header badge row.
- CI: pytest now runs with `pytest-cov` and prints a `term-missing` coverage report every run (advisory only — `fail_under = 0`, never blocks). First measured total: 76% across the six hand-written modules (`ui.py` auto-generated, excluded). Per-module: core 96%, datum_dialog 87%, batch_dialog 81%, signals 71%, map_preview 67%, main 73% — gaps are UI plumbing the headless matrix already covers functionally.
- `pytest-cov>=5.0` added to `dev` extras (pyproject + requirements.txt) and `uv.lock`.

### Changed

- CI: new `docker-build` job builds the Dockerfile (no push) on every push / PR, closing the gap that Dockerfile was the only build artifact not verified by CI.
- `Dockerfile`: COPY now includes the three dialog modules added in v0.2.0/v0.3.0 (`batch_dialog.py`, `datum_dialog.py`, `map_preview.py`); CMD runs an explicit `import core` + on-disk file-existence check for every GUI module so a missing COPY fails the Docker build immediately (the bare `from core import ...` smoke of v0.1.x would have passed even with the dialog modules missing because `signals.py` imports them lazily). CMD does not import PySide6 modules — slim bases keep missing glib/fontconfig shared libs and chasing them one-by-one is brittle; runtime GUI import is already covered by the CI test matrix every push. Also installs `libfontconfig1` + `libglib2.0-0` so the container is closer to GUI-runnable in the future.



## [0.3.0] - 2026-08-14

### Added

- **Offline map preview** (`map_preview.py`, code-built dialog): **文件 → 地图预览…** opens a QPainter-drawn world longitude/latitude grid that plots the most recently converted geodetic point(s) at their true geographic position. Zero network, zero new pip dependency, fully runnable under `QT_QPA_PLATFORM=offscreen` in CI. `SignalHandler.perform_conversion` captures `last_input_geodetic` (when the source page is geodetic) and `last_output_geodetic` (any path whose output is geodetic — plotted as red “输出点”; input as blue “输入点”). Clicking the canvas reverse-maps the pixel to a (lon, lat) and fills the manual-entry fields; manual entry / click points can be stacked on top of captured conversion points. Out-of-range points are clipped (helper `visible_points()` now also feeds `paintEvent`), and the canvas coordinate math runs in float (sub-pixel accurate round-trip).
- 9 regression tests (`tests/test_map_preview.py`): canvas coordinate math is exact float round-trip; out-of-range points are clipped via `visible_points()`; dialog loads captured input (blue) / output (red) geodetic points in order; with no geodetic captured yet the dialog surfaces a status hint instead of crashing on None; non-numeric manual entry surfaces an error rather than raising into the event loop; the 「文件」menu wires up the map action; `perform_conversion` geodetic→ECEF captures `last_input_geodetic` (DMS input) and leaves output `None`; ECEF→geodetic captures `last_output_geodetic` (recovers Beijing to <1e-3°); `show_map_preview` constructs the dialog and bubbles a captured point through to the canvas point list end-to-end.

## [0.2.0] - 2026-08-14

### Added

- **Custom CRS (EPSG / PROJ string) input**: a fifth projection panel lets the user type any EPSG code (`EPSG:4326`, `EPSG:4490`), full PROJ string, or WKT. A Validate button parses it through PROJ before saving so typos surface immediately. The string passes through `core.py` verbatim, exposing the engine's CRS-agnostic support without editing `ui.py` (which is Qt Designer generated). Selecting Custom CRS in the main-window projection dropdown (`comboBox_5` / `comboBox_6`) routes through `get_crs_definition`'s new Custom CRS branch; empty / invalid strings raise ValueError rather than degrading to the raw input identity transform of P0 #5.
- 7 regression tests (`tests/test_custom_crs.py`): EPSG code pass-through, full PROJ string pass-through, empty string fail-fast, invalid CRS surfaces error, main-window dropdown has the Custom CRS option, dialog default stays EPSG:4326, end-to-end geodetic→Web Mercator via Custom CRS.
- **Batch CSV conversion** (`batch_dialog.py` + `core.convert_point`): **File → 批量 CSV 转换…** converts a three-column decimal CSV without touching the single-point panel. `convert_point` is a pure-math dispatcher routing `(src_kind, tgt_kind)` to the same six atomic `pyproj` transforms the GUI uses — no second code path. The dialog chooses kind / ellipsoid / projection independently of the main-panel comboboxes; header rows (`lat/lon/h`, `x/y/z`, case-insensitive), empty rows, and parse failures are skipped and reported; plane targets write two columns (no height), ECEF / Geodetic targets write three.
- 13 regression tests (`tests/test_batch_csv.py`): the 6 `convert_point` paths each match a pyproj oracle built from the same CRS strings; same-kind and unknown-kind pairings raise ValueError; `_normalize_projection_params_keys` rewrites long→short projection names; `show_projection_dialog` stores normalized keys; the 「文件」menu wires up the batch action; BatchDialog converts a 3-row Beijing geodetic CSV to UTM-south plane CSV with real projected (not raw `lon/lat` coordinates; same-kind early-returns without writing output.

### Changed

- `ProjectionDialog.projection_types` is now `self.projection_types` (single source) instead of a hardcoded list literal in `on_projection_button_click` — 5 entries including Custom CRS. Page index resolution uses `.index()` on the instance list.
- `save_settings` / `load_settings` / `get_projection` now persist a `crs_string` field on every projection entry (empty for the four preset projections, populated by Custom CRS).
- `test_review_fixes` updated to expect 5 projection keys + the unified `{zone, central_meridian, hemisphere, crs_string}` schema.
- `ellipsoid_to_proj` hardcoded dict (previous returning `+datum=WGS84` / explicit `+a`-plus-`+towgs84` mixes in TWO duplicated copies inside `get_crs_for_kind` and `get_crs_definition`) is replaced by a single `SignalHandler._ellipsoid_proj_string(ellipsoid)` helper reading `self.datum_transforms` defaults; this is now the single source for every ellipsoid fragment, consumed by both `get_crs_for_kind` and `get_crs_definition`. WGS84's default is still written as `+datum=WGS84` (rather than the explicit `+a/.../rf/.../+towgs84=0` form) because pyproj's datum-hub routing requires that marker — verified that an explicitly-written WGS84 target silently disables the source's non-zero `+towgs84` helmert, collapsing cross-datum shifts to zero. WGS84 falls back to the explicit `+a/.../rf/.../+towgs84=` form only when the user arms a non-default set on WGS84 in DatumTransformDialog.
- 9 regression tests (`tests/test_datum_transform.py`): default `+towgs84=0` matches legacy identity for every ellipsoid (refactor regression guard); custom `+towgs84=100,200,300,0,0,0,0` on Beijing54 shifts ECEF by exactly (100, 200, 300) m vs default-zero; round-trip between two non-trivial datums recovers input geodetic to <1e-6 deg; WGS84's towgs84 is now user-overridable (no longer special-cased to `+datum=WGS84`); `_ellipsoid_proj_string` raises on unknown ellipsoid; `convert_point` propagates datum params end-to-end; the 「文件」menu wires up the datum action; `DatumTransformDialog._save_and_accept` writes `datum_transforms.json` and updates live in-memory state; `_load_datum_transforms` reads the file on next session.

### Fixed

- **P0 silent key mismatch**: `ProjectionDialog.get_projection()` returned long-named keys (`Gauss-Krüger Projection 3`) but `perform_conversion` looked up `self.projection_params.get(<combo short name>)` — the lookup missed, fell to empty params, and the user's ProjectionDialog settings (zone / central meridian / hemisphere / Custom CRS string) silently never took effect (both Gauss-Krüger projections always defaulted to CM=105 / 108). `_normalize_projection_params_keys` now rewrites long→short inside `show_projection_dialog`'s accept branch before storing. (UTM / EPSG 3857 / Custom CRS long and short names happened to match, so only the two GK projections were silently wrong.)

## [0.1.1] - 2026-08-11

### Added

- Six-path topology diagram (`assets/readme/paths.svg`) and numeric proof board (`assets/readme/proof.svg`) in README.
- Project logo plus a flat light hero (`assets/readme/hero.svg`).
- README mode visual refresh (English + 中文) with badge row, preview/proof dual column, and section ordering.
- Python 3.10 / 3.11 / 3.12 matrix in CI; CI now reads the project ruff config (I001/F401/F811/C4 alongside E9/F63/F7/F82).
- Import-smoke step in CI covering all hand-written modules.
- `pyproject` metadata: keywords, project URLs (Repository / Homepage / Issues), and PyPI classifiers.
- `requirements.txt` now lists dev tools (pytest, ruff) in sync with the `dev` extra so `pip install -r requirements.txt` can also run the test suite.
- SPDX MIT license headers on every hand-written `.py` (`ui.py` exempt — Qt Designer generated); `scripts/check_license_headers.py` enforced locally via pre-commit.
- `.pre-commit-config.yaml` with ruff check / ruff format and the SPDX header hook.
- GitHub issue templates (bug report with conversion-path + pyproj oracle checklist; feature request) and a PR template that ticks the affected conversion path and verification steps.

### Changed

- Bumped GitHub Actions to Node.js 24-capable versions: `actions/checkout@v7`, `actions/setup-python@v7`, `astral-sh/setup-uv@v8.3.2` (clears the Node.js 20 deprecation annotation).
- Ruff stricter rules: import ordering (I001), unused imports (F401), redefined names (F811), unnecessary comprehensions/calls (C4). Designer-generated `ui.py` is per-file-ignored for the import rules.

### Removed

- Early logo exploration sketches (`logos/concepts/*.svg`, `logos/iterations/*.svg`) — the final logo is the single source of truth at `assets/readme/hero.svg`.

### Fixed

- `ecef_to_plane` now passes Z through `transformer.transform` instead of dropping height — the previous Y axis came back as 0 (missing ≈4.85 million meters for Beijing).
- `plane_to_ecef` uses the user-provided height as Z instead of a hardcoded 0.
- `ProjectionDialog` now exposes `get_projection`; previously the projection menu clicked the missing method and raised `AttributeError`.
- CGCS2000 datum no longer crashes pyproj: replaced `+datum=CGCS2000` with the explicit ellipsoid parameters `+a=6378137 +rf=298.257222101 +towgs84=0,0,0`.
- UTM hemisphere input "northern"/"southern" no longer routes to `+south` (a multi-million-meter equatorial flip).
- `perform_conversion` now routes each coordinate kind to its correct CRS via `get_crs_for_kind`; previously the same plane CRS string leaked into geodetic / ECEF paths and silently returned raw `(lon, lat, ...)` as if transformed.
- Central-meridian formulas corrected (GK3 = zone × 3, GK6 = zone × 6 − 3, UTM = zone × 6 − 183) with zone-range validation.
- Selecting the *same* input and output coordinate kind now surfaces a "no need to convert" notice instead of silently doing nothing.
- Duplicate `pushButton.clicked.connect(perform_conversion)` connection removed (the convert callback used to fire twice per click).
- Architecture diagram no longer references `window.py` (dead module removed from the repo) — CI COPY in Dockerfile also fixed.
- DMS examples in README (English + 中文) corrected to the `39:54:43.39N` form that the parser actually accepts.

## [0.1.0] - 2026-06-08

### Added

- Initial release with full coordinate conversion functionality.
- Support for Geodetic, ECEF, and Projected coordinate systems.
- Gauss-Krüger (3° / 6° zones), UTM, and EPSG:3857 projections.
- Decimal degrees ↔ DMS (degrees-minutes-seconds) conversion.
- PROJ-based transformation engine via pyproj.
- Projection parameter persistence via JSON configuration.
- PySide6 graphical user interface.
