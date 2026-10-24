<p align="center"><img src="assets/readme/hero.svg" alt="CoordMaster" width="100%"></p>
<p align="center"><a href="README.md">English</a> · <strong>中文</strong></p>

# CoordMaster

**离线坐标转换桌面工具**，适用于 GIS、测绘和地质工程中的坐标检查、单点计算与 CSV 批处理。界面采用 Windows 11 Fluent 风格，转换由 [pyproj / PROJ](https://pyproj4.github.io/pyproj/stable/) 完成，无须账户和网络。

## 功能

- **单点转换**：按 EPSG 编号或名称搜索源、目标坐标参考系（CRS）；支持地理坐标、投影平面坐标和 ECEF，提供坐标单位、转换操作和已知精度信息。
- **输入与结果**：十进制度或度分秒输入、交换源/目标 CRS、结果复制；缺失高度不会被默默当成 0。
- **批量 CSV**：文件预览、表头识别与坐标列映射，允许经纬度/高度列乱序；后台执行、进度反馈、取消与原子文件输出。GUI 默认保留原始字段，追加 `result_lon/lat/h`、`result_E/N/h` 或 `result_X/Y/Z`，以及 `conversion_status`（`ok`、`error`、`blank`）和 `conversion_error`。列名冲突不区分大小写，自动加 `_2`、`_3` 等后缀，不覆盖原列；无表头输入不添加表头。坏坐标保留原记录并留空结果；非空记录列宽不一致则拒绝整个文件，不替换已有输出。`h` 表示可选高度／椭球高，不是垂直基准转换；ECEF 的 `Z` 是空间直角坐标。可明确选择“仅输出转换坐标（兼容旧版）”得到跳过坏行的原三列格式；CLI 和直接 Worker 调用默认保持兼容。
- **离线地图**：可折叠的 QPainter 经纬网，查看输入点和输出点位置。它是地理位置示意图，不包含在线道路底图。
- **偏好设置**：中文/英文、浅色/深色/跟随系统、投影参数和 Helmert 七参数；配置保存在用户目录。
- **CLI**：独立于 GUI 的命令行入口，适合脚本和批量任务。

## Windows 便携版

下载并**完整解压**对应的 **Windows x64 便携 ZIP**（正式版与内部复核版文件名不同），双击 `CoordMaster/CoordMaster.exe`。不需要安装 Python；请保留 `_internal` 目录。

项目中执行 `powershell -NoProfile -File scripts/build_windows.ps1` 可重建便携版；目标 ZIP 已存在时脚本会拒绝覆盖，可用 `-ArchiveName` 指定新的 ZIP 文件名，并自动生成同名 `.sha256`。当前不包含安装器或代码签名，Windows 可能出现首次运行信誉提示。

v0.5.0 使用单独命名的候选 ZIP。在真实 Windows 界面验收与第三方再分发审查完成前，**仅供内部复核，不对外发布**。解压前用 `Get-FileHash -Algorithm SHA256 <ZIP 文件>` 与同名 `.sha256` 校验文件核对。

## 从源码运行

需要 Python 3.12+、[uv](https://docs.astral.sh/uv/)：

```powershell
uv sync --frozen
uv run python main.py
```

开发环境和测试：

```powershell
uv sync --frozen --extra dev
uv run pytest -q
uv run ruff check .
```

命令行示例（**地理坐标 CLI 中 `--x` 表示纬度，`--y` 表示经度**）：

```powershell
uv run python cli.py geodetic ecef --x 39.912055 --y 116.404167 --z 50
uv run python cli.py geodetic plane --source-crs EPSG:4326 --target-crs EPSG:32650 --x 39.912055 --y 116.404167
```

运行 `uv run python cli.py --help` 查看全部参数。

## 专业使用须知

PROJ 会依据 CRS 定义选择可用的转换操作；请核对**适用区域、参数来源、坐标轴、单位和实际使用的基准转换方法**。转换操作的标称精度不等于工程成果的测绘认证精度。历史七参数配置中的零值仅代表恒等假设，不证明不同基准实际重合。附加椭球高不等于进行了垂直基准转换。

本工具定位为专业辅助软件，不替代有资质的测绘成果校核。

## 维护与许可证

- `core.py`：无 GUI 依赖的计算引擎；`main.py` 和 `ui.ui`：主窗口；`ui.py` 由 `pyside6-uic` 生成；`batch_dialog.py`、`crs_dialog.py`：批量和 CRS 选择；`cli.py`：命令行。
- 配置：Windows `%APPDATA%\CoordMaster`；可设置 `COORDMASTER_CONFIG_DIR` 覆盖。
- 项目源码使用 MIT 许可证（`LICENSE`）。便携分发包含另行授权的 Qt/PySide6、pyproj/PROJ 等组件；`THIRD_PARTY_NOTICES.txt` 说明 LGPL 动态库替换方式及待核查的再分发事项。内部许可复核包已收录目前识别出的依赖许可文本与实际运行版本，但部分预编译库的精确构建来源及 Qt 对应源码交付方案仍待核实。本候选包不构成法律合规认证，公开再分发前需完成该项审查。
- 实际二进制、上游源码包与校验值的对应清单，以及尚未查明的构建来源，见 [`licenses/SOURCE_ACCESS.md`](licenses/SOURCE_ACCESS.md)；这份清单不等于已经履行 LGPL 源码提供义务。
- CI 检查 Python 3.12–3.14 的 Ruff/pytest 及 Windows 便携构建；保留本地 Python 打包和 CLI，不再维护 Docker 或自动 PyPI 发布。
- 自动化 100/125/150% Qt 缩放检查将窗口限制在当前显示器工作区并实际触发转换；这不等于真实 Windows 系统 DPI 验收，也不替代独立视觉评审。
