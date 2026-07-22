# CoordMaster

**Desktop coordinate conversion — PySide6 UI + PROJ-backed transforms for everyday CRS work.**

[English](README.md) | [中文](README.zh-CN.md)

[![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Small survey/GIS helper: pick source/target CRS, convert coordinates, inspect results in a desktop shell. Packaging metadata describes PySide6 + PROJ stack; UV lock path available for CI.

## Preview

![CoordMaster](docs/screenshots/preview.png)

## Install / run

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
# or: uv sync
python main.py
pytest tests/
```

## Scope

- **In:** interactive CRS conversion, local productivity
- **Out:** certified cadastral production — validate critical survey results with licensed software when required

## License

MIT. See [LICENSE](LICENSE).
