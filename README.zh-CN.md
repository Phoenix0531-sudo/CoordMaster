# CoordMaster

**基于 PySide6 与 PROJ 的桌面坐标转换工具。**

[English](README.md) | [中文](README.zh-CN.md)

[![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

测绘 / GIS 日常 CRS 变换小工具。

## 预览

![CoordMaster](docs/screenshots/preview.png)

## 功能

- 基于 PROJ 的坐标变换
- PySide6 桌面界面
- 支持 UV lock 的 CI 路径

## 快速开始

### 安装

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
```

### 使用

```bash
python main.py
pytest tests/
```

## 项目结构

```
# desktop entry + PROJ bindings
tests/  docs/
```

## 说明

关键测绘成果请用经认证软件复核。

## 许可证

MIT。在注明出处的前提下可商业使用（以 LICENSE 为准）。详见 [LICENSE](LICENSE)。
