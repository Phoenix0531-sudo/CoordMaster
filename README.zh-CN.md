# CoordMaster

**基于 PySide6 与 PROJ 的桌面坐标转换工具**

[English](README.md) | [中文](README.zh-CN.md)

![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)

基于 PySide6 与 PROJ 的桌面坐标转换工具。

> 作者：[Phoenix0531-sudo](https://github.com/Phoenix0531-sudo) · 欢迎学习、二次开发与**商业使用**，请保留本仓库署名与许可证声明。

## 技术栈

Python · PySide6 · PROJ

## 功能特性

- 常见坐标系互转
- 桌面 GUI（PySide6）
- 依赖 PROJ 做可靠投影

## 快速开始

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
```

```bash
pip install -r requirements.txt
python main.py
```

更完整的英文说明见 [README.md](README.md)。

## 仓库结构（摘要）

```
CoordMaster/
├─ .github/
├─ docs/
├─ CHANGELOG.md
├─ core.py
├─ Dockerfile
├─ LICENSE
├─ main.py
├─ projection_settings.json
├─ README.md
├─ README.zh-CN.md
├─ requirements.txt
├─ signals.py
├─ ui.py
├─ window.py
```

## 测试

```bash
pip install pytest
pytest -q
```

仓库内 `tests/` 至少包含 smoke 测试；有完整测试套件时以 CI 为准。

## CI

GitHub Actions（`push` / `pull_request`）会：

- 安装依赖（requirements / pyproject）
- 运行 `pytest`（**硬失败**）
- 尽力做语法/结构检查

## 许可证

[MIT](LICENSE) — 可自由使用、修改、分发与**商用**，需保留版权与许可声明（提及本仓库 / 作者即可）。

## 关于

维护者：[Phoenix0531-sudo](https://github.com/Phoenix0531-sudo)
