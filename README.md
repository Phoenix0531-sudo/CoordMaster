<p align="center"><img src="logos/export/logo-192.png" width="88" height="88" alt="CoordMaster logo"></p>
<h1 align="center">CoordMaster</h1>
<p align="center"><strong>Offline coordinate conversion for Windows</strong></p>
<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Platform-Windows%20x64-2563EB?style=flat-square" alt="Windows x64"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.12%2B-2563EB?style=flat-square" alt="Python 3.12 or newer"></a>
  <a href="https://proj.org/"><img src="https://img.shields.io/badge/Engine-PROJ-111827?style=flat-square" alt="Powered by PROJ"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-111827?style=flat-square" alt="MIT license"></a>
</p>
<p align="center">English · <a href="README.zh-CN.md">简体中文</a></p>
<p align="center"><a href="#quick-start">Quick start</a> · <a href="#batch-csv">Batch CSV</a> · <a href="#command-line">CLI</a> · <a href="https://github.com/Phoenix0531-sudo/CoordMaster/releases">Releases</a> · <a href="LICENSE">MIT license</a></p>

Convert individual points or CSV files between geographic, projected and Earth-centered Earth-fixed (ECEF) coordinates. CoordMaster uses [PROJ through pyproj](https://pyproj4.github.io/pyproj/stable/) and runs offline without an account.

![CoordMaster converting WGS 84 latitude 0°, longitude 117° to UTM zone 50N, yielding easting 500000 m and northing 0 m](docs/screenshots/preview.png)

*Current source build, rendered with Qt. This example carries the supplied 42 m ellipsoidal height through the horizontal conversion.*

## Quick start

**From source** with Python 3.12+ and [uv](https://docs.astral.sh/uv/):

```powershell
uv sync --frozen
uv run --frozen python main.py
```

Pick a source and target CRS by EPSG code, name or complete definition. Enter decimal degrees or degrees, minutes and seconds, then press **Convert**. Expand **Operation details** to inspect the operation reported by PROJ. Use **Copy results** to export the current values or **Map preview** to inspect the points on the offline graticule and add manual points. Press **F1** for the help center. Settings supports English and Chinese plus light, dark and system appearance.

**Windows portable builds.** The [v0.4.1 release](https://github.com/Phoenix0531-sudo/CoordMaster/releases/tag/v0.4.1) has no attached Windows binary. To try the interface shown above, run the source build. If you have a supplied Windows x64 ZIP, extract the entire archive and run `CoordMaster/CoordMaster.exe` alongside its `_internal` folder. No Python installation is required. The frozen v0.5.0 RC5 package remains an internal review candidate.

## Batch CSV

Preview the input, confirm the header and map the coordinate columns in any order. The default GUI export retains the original fields and appends result columns, `conversion_status` and `conversion_error`. Invalid coordinate rows retain their original data and have empty results. Headerless input stays headerless, and conflicting result column names get a numeric suffix. For the legacy coordinate-only export, choose **Coordinates only (legacy compatibility)**.

![Batch CSV preview mapping latitude, longitude and ellipsoidal height from a sample file](docs/screenshots/batch-en.png)

Conversion runs in the background and can be cancelled. Existing output is replaced only after successful completion. Inconsistent nonempty record widths are rejected in the default append mode.

## Command line

For geographic inputs, `--x` is latitude and `--y` is longitude. Reproduce the point in the screenshot with this command:

```powershell
uv run --frozen python cli.py geodetic plane --source-crs EPSG:4326 --target-crs EPSG:32650 --x 0 --y 117 --z 42
```

```text
500000.000000 0.000000 42.000000
```

The three output fields are easting, northing and ellipsoidal height in metres. For ECEF output, use `geodetic ecef`. Run `uv run --frozen python cli.py --help` for all options.

## Accuracy and datum parameters

Check the CRS, axis order, units, operation area and parameter provenance for the work at hand. PROJ reports operation accuracy where available. Manual Helmert parameters require explicit activation, and zero parameters describe an identity assumption. Carried-through ellipsoidal heights retain their original meaning. Use an independently validated workflow for regulated survey deliverables.

## Development and licensing

```powershell
uv sync --frozen --extra dev
uv run --frozen pytest -q
uv run --frozen ruff check .
```

See [Contributing](CONTRIBUTING.md) and the [documentation index](docs/index.md). The [Windows build script](scripts/build_windows.ps1) writes a portable ZIP and SHA-256 sidecar. Use `-ArchiveName` for a fresh filename. Windows preferences default to `%APPDATA%\CoordMaster` and can be isolated with `COORDMASTER_CONFIG_DIR`.

The project is [MIT licensed](LICENSE). Bundled Qt/PySide6 and pyproj/PROJ have separate terms. See [third-party notices](THIRD_PARTY_NOTICES.txt) and [source archive and provenance records](licenses/SOURCE_ACCESS.md) for replacement instructions, corresponding-source requirements and remaining redistribution review.
