<div align="center">

# CoordMaster

**Desktop coordinate conversion tool built with PySide6 and PROJ**

[English](README.md) | [中文](README.zh-CN.md)

![CI](https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg)

**坐标转换桌面工具 | Coordinate Conversion Desktop Tool**

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![PySide6](https://img.shields.io/badge/PySide-6.6-green)
![PROJ](https://img.shields.io/badge/PROJ-9.x-orange)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-lightgrey)

</div>

基于 PySide6 和 PROJ 库的桌面坐标转换工具，支持大地坐标、空间直角坐标（ECEF）和平面投影坐标之间的实时双向转换，覆盖高斯-克吕格、UTM 和 Web Mercator 等主流投影系统。

> A desktop coordinate conversion tool built with PySide6 and the PROJ library. It supports real-time bidirectional conversion among geodetic coordinates, ECEF (Earth-Centered Earth-Fixed) coordinates, and projected planar coordinates, covering major projection systems such as Gauss-Krueger, UTM, and Web Mercator.

---

## 技术特性 | Features

| 中文特性 | English Feature | 说明 / Description |
|---------|----------------|-------------------|
| 多坐标系转换 | Multi-CRS Conversion | 大地坐标、ECEF 空间直角坐标、平面投影坐标互转 |
| 多种投影支持 | Multiple Projections | Gauss-Krueger 3/6 度带、UTM、EPSG:3857 |
| 度分秒格式 | DMS Format Support | 十进制度与度分秒双向转换 |
| PROJ 引擎 | PROJ Engine | 基于 pyproj 精确计算，支持自定义椭球参数 |
| 参数持久化 | Parameter Persistence | 投影参数自动保存为 JSON 配置文件 |
| 图形界面 | Native GUI | 基于 PySide6 的桌面应用，操作直观 |
| 实时转换 | Real-time Conversion | 输入即转换，即时显示结果 |

---

## 目录 | Table of Contents

- [数据准备 | Data Preparation](#数据准备--data-preparation)
- [核心原理 | Core Method](#核心原理--core-method)
- [模块文档 | Module Reference](#模块文档--module-reference)
- [快速开始 | Quick Start](#快速开始--quick-start)
- [输出说明 | Output](#输出说明--output)
- [安装与运行 | Installation](#安装与运行--installation)
- [Docker 使用 | Docker Usage](#docker-使用--docker-usage)
- [项目结构 | Project Structure](#项目结构--project-structure)
- [引用 | Citation](#引用--citation)
- [许可证 | License](#许可证--license)

---

## 数据准备 | Data Preparation

本工具不需要外部数据集。用户只需准备目标点的大地坐标（经纬度、高程）或空间直角坐标（X, Y, Z），在界面中输入即可进行转换。

> This tool requires no external datasets. Users only need to prepare geodetic coordinates (latitude, longitude, elevation) or ECEF Cartesian coordinates (X, Y, Z) and input them through the interface for conversion.

---

## 核心原理 | Core Method

CoordMaster 基于 PROJ 库（通过 pyproj 绑定）实现坐标转换。PROJ 是一个通用的坐标转换库，能够将地理空间坐标从一个参考系（CRS）精确转换到另一个参考系。工具内置了常用的椭球参数和投影类型，支持 EPSG 标准编码的坐标系定义。

> CoordMaster performs coordinate transformations via the PROJ library through its Python binding pyproj. PROJ is a generic coordinate transformation library that accurately converts geospatial coordinates from one Coordinate Reference System (CRS) to another. The tool includes built-in ellipsoid parameters and projection types, supporting EPSG-standard CRS definitions.

支持的核心转换链路：

- **大地坐标 (Geodetic)** ↔ **空间直角坐标 (ECEF)**
- **大地坐标 (Geodetic)** ↔ **平面投影坐标 (Projected)**
- **空间直角坐标 (ECEF)** ↔ **平面投影坐标 (Projected)**

---

## 模块文档 | Module Reference

| 模块 | 功能 |
|------|------|
| `main.py` | 应用入口，初始化 QApplication 和主窗口 |
| `core.py` | 坐标转换核心引擎，封装 pyproj Transformer |
| `ui.py` | Qt UIC 生成的界面类 |
| `ui.ui` | Qt Designer 界面定义文件 |
| `signals.py` | 信号槽管理器，处理用户交互逻辑 |
| `window.py` | 主窗口定义，连接 UI 与信号槽 |
| `projection_settings.json` | 投影参数持久化存储 |

---

## 快速开始 | Quick Start

```bash
# 克隆仓库
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster

# 安装依赖
pip install -r requirements.txt

# 启动应用
python main.py
```

启动后在界面中输入源坐标，选择源 CRS 和目标 CRS，点击转换按钮即可获得结果。

---

## 输出说明 | Output

转换结果直接在界面中显示。支持以下输出格式：

- **十进制坐标**：如 `39.9042, 116.4074`
- **度分秒 (DMS)**：如 `39°54'15.12"N, 116°24'26.64"E`
- **平面坐标 (米)**：如 `X=21545678.90, Y=4423456.78`
- **ECEF 坐标 (米)**：如 `X=-2157345.67, Y=4389765.43, Z=4077989.01`

---

## 安装与运行 | Installation

### 系统要求

- Python 3.8 或更高版本
- Windows 7+ / Linux / macOS
- 显示环境（用于 GUI 渲染）

### 依赖安装

```bash
pip install -r requirements.txt
```

如果系统中尚未安装 PROJ 库，pyproj 将自动携带预编译的 PROJ 二进制文件。

### 运行

```bash
python main.py
```

---

## Docker 使用 | Docker Usage

CoordMaster 是 PySide6 桌面 GUI 应用，Docker 环境主要用于**构建验证、依赖安装测试和 CI 流程**，不适合作为主要的 GUI 运行方式。

> CoordMaster is a PySide6 desktop GUI application. The Docker environment is intended for **build verification, dependency installation testing, and CI workflows** — it is not suitable as the primary GUI runtime.

```bash
# 构建镜像
docker build -t coordmaster:latest .

# 验证导入（非交互模式）
docker run --rm coordmaster:latest python -c "from core import CoordinateConverterCore; print('Import OK')"
```

---

## 项目结构 | Project Structure

```
CoordMaster/
├── core.py                  # 坐标转换核心引擎
├── main.py                  # 应用入口
├── ui.py                    # Qt 界面类
├── ui.ui                    # Qt Designer 界面
├── signals.py               # 信号槽管理器
├── window.py                # 主窗口定义
├── projection_settings.json # 投影参数配置
├── requirements.txt         # Python 依赖
├── Dockerfile               # Docker 构建文件
├── LICENSE                  # MIT 许可证
├── .gitignore               # Git 忽略规则
├── .editorconfig            # 编辑器配置
├── CHANGELOG.md             # 变更日志
└── docs/
    └── index.md             # GitHub Pages 入口
```

---

## 引用 | Citation

```bibtex
@software{coordmaster2026,
  title = {CoordMaster: Coordinate Conversion Desktop Tool},
  year = {2026},
  url = {https://github.com/Phoenix0531-sudo/CoordMaster}
}
```

---

## 许可证 | License

本项目基于 MIT 许可证开源。详见 [LICENSE](LICENSE) 文件。

> This project is open-sourced under the MIT License. See the [LICENSE](LICENSE) file for details.

---

<div align="center"><strong>Made for the geospatial and surveying community</strong></div>

## License

[MIT](LICENSE) — free for commercial use with attribution.
