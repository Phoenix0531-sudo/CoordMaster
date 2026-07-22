# CoordMaster

**桌面坐标转换工具（PySide6 + PROJ/pyproj）**

[English](README.md) | [中文](README.zh-CN.md)

![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)

CoordMaster 是一个**轻量桌面坐标转换工具**：十进制度 ↔ 度分秒，以及通过 **pyproj**（PROJ）做常见大地坐标 / 投影坐标转换。

面向 Windows 上的快速交互；核心在 `core.py`，可在无 GUI 环境下做单元测试。

## 为什么做这个

外业与 GIS 场景频繁在 DMS、十进制度、投影坐标系之间切换。专用小工具比打开完整 GIS 套件更快。

## 功能

- 经纬度十进制度 ↔ 度分秒（处理秒溢出等边界）
- 基于 `pyproj.Transformer` 的投影转换（参数见 `projection_settings.json`）
- PySide6 界面，信号在 `signals.py` 绑定

## 安装

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt
```

依赖：`PySide6`、`pyproj`。

## 使用

```bash
python main.py
```

无界面 API：

```python
from core import CoordinateConverterCore

c = CoordinateConverterCore()
print(c.convert_decimal_to_dms(39.912053, "lat"))
print(c.convert_dms_to_decimal("31:13:49.44N"))
```

## 测试

```bash
pytest tests/
```

## 目录结构

```
main.py / core.py / signals.py / ui.py
projection_settings.json
tests/test_dms.py
```

## 明确不做

- 不是完整 GIS（无图层、底图、批量 shapefile 流水线）
- 不是 Web 服务

## 许可证

MIT。可在署名前提下商用。见 [LICENSE](LICENSE)。
