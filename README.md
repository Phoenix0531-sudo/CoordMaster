# CoordMaster

**Desktop coordinate conversion utility powered by PySide6 and PROJ.**

[English](README.md) | [中文](README.zh-CN.md)

[![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Everyday CRS transforms for survey / GIS helpers.

## Preview

![CoordMaster](docs/screenshots/preview.png)

## Features

- PROJ-backed coordinate transforms
- PySide6 desktop UI
- UV-lock capable CI path

## Get started

### Install

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
```

### Usage

```bash
python main.py
pytest tests/
```

## Project layout

```
# desktop entry + PROJ bindings
tests/  docs/
```

## Notes

Validate critical survey results with certified software when required.

## License

MIT. Free for commercial use with attribution where applicable. See [LICENSE](LICENSE).
