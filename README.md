# CoordMaster

**Desktop coordinate conversion utility — PySide6 + PROJ.**

[English](README.md) | [中文](README.zh-CN.md)

[![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

Desktop coordinate conversion utility — PySide6 + PROJ.

Survey / GIS helper for everyday CRS transforms.


## Features

- 🗺️ PROJ-backed coordinate transforms
- 🖥️ PySide6 desktop UI
- ✅ UV-lock capable CI path

## Get started

### Install

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
# or: uv sync
```

### Usage

```bash
python main.py
pytest tests/
```

## Project layout

```
# desktop entry + PROJ bindings as in tree
tests/  docs/
```

## Notes

Local productivity tool — validate critical survey results with certified software when required.

## License

MIT. Free for commercial use with attribution where applicable. See [LICENSE](LICENSE).
