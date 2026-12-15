<p align="center"><img src="logos/export/logo-192.png" width="88" height="88" alt="CoordMaster 图标"></p>
<h1 align="center">CoordMaster</h1>
<p align="center"><strong>Windows 离线坐标转换工具</strong></p>
<p align="center">
  <a href="#快速开始"><img src="https://img.shields.io/badge/Platform-Windows%20x64-2563EB?style=flat-square" alt="Windows x64"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/Python-3.12%2B-2563EB?style=flat-square" alt="Python 3.12 或更新版本"></a>
  <a href="https://proj.org/"><img src="https://img.shields.io/badge/Engine-PROJ-111827?style=flat-square" alt="PROJ 转换引擎"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-111827?style=flat-square" alt="MIT 许可证"></a>
</p>
<p align="center"><a href="README.md">English</a> · 简体中文</p>
<p align="center"><a href="#快速开始">快速开始</a> · <a href="#批量-csv">批量 CSV</a> · <a href="#命令行">CLI</a> · <a href="https://github.com/Phoenix0531-sudo/CoordMaster/releases">发布记录</a> · <a href="LICENSE">MIT 许可证</a></p>

在地理坐标、投影坐标和地心地固坐标（ECEF）之间进行单点转换或 CSV 批处理。CoordMaster 通过 [pyproj 使用 PROJ](https://pyproj4.github.io/pyproj/stable/)，无需联网或登录。

![CoordMaster 将 WGS 84 纬度 0°、经度 117° 转为 UTM 50N，得到东坐标 500000 米、北坐标 0 米](docs/screenshots/preview-zh.png)

*当前源码版的 Qt 渲染截图。这个水平转换示例保留了输入的 42 米椭球高。*

## 快速开始

**从源码运行**，需要 Python 3.12+ 和 [uv](https://docs.astral.sh/uv/)：

```powershell
uv sync --frozen
uv run --frozen python main.py
```

按 EPSG 编号、名称或完整定义查找源和目标坐标参考系（CRS）。输入十进制度或度分秒，点击「转换」。展开「转换信息」可查看 PROJ 报告的操作。点击「复制结果」可复制当前数值，打开「地图预览」可在离线经纬网上查看转换点并手动打点。按 **F1** 打开帮助。设置支持中英文和浅色、深色、跟随系统外观。

**Windows 便携版。** [v0.4.1 发布记录](https://github.com/Phoenix0531-sudo/CoordMaster/releases/tag/v0.4.1)没有附带 Windows 二进制文件。要体验上图界面，请从源码运行。如已取得 Windows x64 ZIP，请完整解压，再运行 `CoordMaster/CoordMaster.exe`，并保留同目录的 `_internal`。无需安装 Python。冻结的 v0.5.0 RC5 仍是内部复核候选包。

## 批量 CSV

预览输入、确认表头，并按需要映射任意顺序的坐标列。GUI 默认导出原始字段，并追加转换结果、`conversion_status` 和 `conversion_error`。坐标有误的行保留原始数据，结果留空。无表头的输入保持无表头，冲突的结果列名会加数字后缀。需要旧版格式时，选择「仅输出转换坐标（兼容旧版）」。

![批量 CSV 界面从示例文件中映射纬度、经度和椭球高](docs/screenshots/batch-zh.png)

批量转换在后台运行，可以取消。任务成功完成后才替换已有输出文件。默认追加模式会拒绝非空记录列数不一致的文件。

## 命令行

源坐标为地理坐标时，`--x` 表示纬度，`--y` 表示经度。以下命令可以复算截图中的点：

```powershell
uv run --frozen python cli.py geodetic plane --source-crs EPSG:4326 --target-crs EPSG:32650 --x 0 --y 117 --z 42
```

```text
500000.000000 0.000000 42.000000
```

三项输出依次是东坐标、北坐标和椭球高，单位均为米。要输出 ECEF，使用 `geodetic ecef`。运行 `uv run --frozen python cli.py --help` 查看全部选项。

## 精度与基准参数

请根据项目核对 CRS、轴序、单位、适用区域和参数来源。PROJ 会报告可用的操作精度。手动 Helmert 七参数须明确启用，零参数仅代表恒等假设。随水平结果保留的椭球高仍具有原来的含义。受监管的测绘成果应使用独立校核流程。

## 开发与许可证

```powershell
uv sync --frozen --extra dev
uv run --frozen pytest -q
uv run --frozen ruff check .
```

参阅[贡献指南](CONTRIBUTING.md)和[文档索引](docs/index.md)。[Windows 构建脚本](scripts/build_windows.ps1)生成便携 ZIP 和 SHA-256 校验文件，可用 `-ArchiveName` 指定新文件名。Windows 默认配置目录是 `%APPDATA%\CoordMaster`，可通过 `COORDMASTER_CONFIG_DIR` 隔离。

项目使用 [MIT 许可证](LICENSE)。打包的 Qt/PySide6 和 pyproj/PROJ 适用各自的许可条款。动态库替换说明、对应源码提供要求及待复核事项见[第三方许可声明](THIRD_PARTY_NOTICES.txt)和[源码包与来源记录](licenses/SOURCE_ACCESS.md)。
