# H5 Neural Behavior DataViewer

本项目是一个本地 H5 神经行为数据查看器，使用 PyQt6 + h5py + matplotlib 实现。代码优先导入 PyQt6；如果环境中没有 PyQt6 但有 PySide6，会自动 fallback 到 PySide6。

## 功能

- 选择文件夹并扫描 `.h5` / `.hdf5` 文件。
- 左侧显示 H5 文件列表。
- 右侧嵌入 matplotlib 绘图。
- `Trajectory / 行为轨迹` 模式：对每个 trial 的 `behaviorAligned[:, 2:4]` 速度积分得到轨迹，轨迹从 `(960, 540)` 开始，积分位移乘以系数 `2`，并按 target 坐标染色。
- `Neural / 神经活动` 模式：选择单个 trial，在 `EEG-style offset plot` 和 `Heatmap` 两种神经活动显示方式间切换，并显示 `vx` / `vy` 速度曲线。
- Neural 模式下，matplotlib 工具栏左上角的左/右箭头被重定义为上一 trial / 下一 trial。
- 自动跳过缺失 dataset、shape 不符合要求或时间长度为 0 的 trial，并在状态栏提示 warning 数量。

## 项目结构

```text
h5_dataviewer/
    __init__.py
    main.py
    viewer/
        __init__.py
        main_window.py
        h5_loader.py
        plot_widgets.py
        utils.py
    requirements.txt
    README.md
```

## 安装依赖

建议使用虚拟环境：

```bash
cd D:\Data\Code\codex\DataViewer\h5_dataviewer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

如果你已经有包含 PyQt6 或 PySide6，以及 h5py、matplotlib、numpy 的 Python 环境，也可以直接使用该环境运行。

## 运行

方式 1：进入项目目录后运行：

```bash
cd D:\Data\Code\codex\DataViewer\h5_dataviewer
python main.py
```

方式 2：从父目录以模块方式运行：

```bash
cd D:\Data\Code\codex\DataViewer
python -m h5_dataviewer.main
```

启动后点击“选择文件夹”，选择：

```text
D:\Data\Code\codex\DataViewer\Data
```

然后在左侧点击 H5 文件即可查看。

## 数据格式适配

如果你的 H5 文件格式有轻微差异，优先修改：

- `viewer/h5_loader.py`：trial group 搜索规则、dataset 名称、shape 校验、target 读取位置。
- `viewer/plot_widgets.py`：轨迹起点、轨迹缩放系数、速度列索引、神经活动显示方式、最大通道数。
- `viewer/utils.py`：trial 名排序规则、target 坐标 round 精度、H5 文件扫描规则。

当前默认格式：

- trial group 名称：`trial_<i>`
- 神经数据：`bActAligned`，shape `[T, C]`
- 行为数据：`behaviorAligned`，shape `[T, >=8]`
- 速度列：`behaviorAligned[:, 2:4]`
- target：`behaviorAligned[0, 6:8]`
