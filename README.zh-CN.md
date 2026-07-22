# CoordMaster

**桌面坐标转换工具 — PySide6 + PROJ。**

[English](README.md) | [中文](README.zh-CN.md)

[![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

桌面坐标转换工具 — PySide6 + PROJ。

日常 CRS 变换的测绘 / GIS 小帮手。


## 功能

- 🗺️ 基于 PROJ 的坐标变换
- 🖥️ PySide6 桌面界面
- ✅ 支持 UV lock 的 CI 路径

## 快速开始

### 安装

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
# or: uv sync
```

### 使用

```bash
python main.py
pytest tests/
```

## 项目结构

```
# desktop entry + PROJ bindings as in tree
tests/  docs/
```

## 说明

本地生产力工具 — 关键测绘成果请用经认证软件复核。

## 许可证

MIT。在注明出处的前提下可商业使用（以 LICENSE 为准）。详见 [LICENSE](LICENSE)。
