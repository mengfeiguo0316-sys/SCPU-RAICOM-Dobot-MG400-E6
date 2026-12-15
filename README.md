<div align="center">

# RAICOM 睿抗机器人开发者大赛 · 2D+3D 视觉引导 E6 协作机械臂系统（2026 赛季）

**基于越疆 Dobot E6 六轴协作机械臂 × 海康 500 万工业相机 × Intel RealSense D435 × PyQt5 / VS2022 的融合视觉抓取与测高系统**

[![Competition](https://img.shields.io/badge/RAICOM-CAIM_工程创客赛道-1E88E5?style=for-the-badge)](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2026)
[![Awards](https://img.shields.io/badge/2026_战绩-国赛一等奖(全国第二)×2_|_省赛第一-E53935?style=for-the-badge)](#2-2026-赛季竞赛战绩与集训队荣誉)
[![Robot](https://img.shields.io/badge/Robot-Dobot_E6_(6--DOF)-00897B?style=for-the-badge)](#3-硬件基座与软件开发栈)
[![3D Vision](https://img.shields.io/badge/3D_Vision-Intel_RealSense_D435-0288D1?style=for-the-badge)](#5-d435-三维测高与手眼标定核心算法)
[![Python](https://img.shields.io/badge/Control-Python_PyQt5_+_TCP--IP_V4-3776AB?style=for-the-badge)](#6-系统配置与标定文件说明)

**分支切换：**
[`2024`（MG400 + DVS + LabVIEW）](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2024) ·
[`2025`（MG400 + 滑轨 + 双相机 + C# + YOLOv8）](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2025) ·
[`2026`（当前：Dobot E6 六轴 + 2D + RealSense D435 + PyQt5）](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2026)

**团队协作：** [《集训队 Fork 与 PR 提交流程指南（CONTRIBUTING.md）》](CONTRIBUTING.md)

</div>

> **文档说明：** 本 README 遵循工程化系统文档规范编写（文档结构设计参考了开源社区 [`unseek4-cloud/RAICOM2026-VisionRobotics-Dobot`](https://github.com/unseek4-cloud/RAICOM2026-VisionRobotics-Dobot) 的多维度结构化表达），正文所有代码模块、通信协议、标定参数及算法公式均严格对应本分支归档的真实工程文件。

---

## 1. 集训队三年技术演进总览（2024 – 2026）

本仓库完整沉淀智能网联集训队连续三年参加 **RAICOM 睿抗机器人开发者大赛（CAIM 工程创客赛道——视觉系统创新赛项）** 的软硬件架构与代码资产，实现 **连续三年蝉联全国一等奖**。

| 赛季分支 | 核心机械臂与执行硬件 | 视觉感知单元 | 软件与开发技术栈 | 关键技术突破 | 集训队真实战绩 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **[`2024`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2024)** | Dobot MG400 套件（气泵吹/吸 IO 控制） | 海康威视彩色工业相机 | DobotStudio Pro + DobotVisionStudio + MVS + LabVIEW | 多模态模板匹配、仿射坐标变换、几何亚像素测量、LabVIEW 人脸鉴权交互 | **国赛一等奖（全国第二）×1**、国赛二等奖 ×1<br>**省赛一等奖（全省第一）×1**、省二 ×1、省三 ×1 |
| **[`2025`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2025)** | Dobot MG400 + 定制伺服滑轨 + 迷你气泵盒 + 千兆交换机 | 海康彩色相机（俯视）+ 黑白工业相机（仰视） | DobotStudio Pro V2.8 (Lua) + DVS V4.1.1/4.1.2 + MVS + VS2022 (C#) + YOLOv8 | 滑轨拓展作业半径、双工位二次复检闭环、防堆叠网格回收、C# 上位机集成 YOLOv8 推理 | **国赛一等奖 ×1**、国赛二等奖 ×1<br>省赛二等奖 ×2、省赛三等奖 ×1 |
| **[`2026`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2026)** | Dobot E6 六轴协作机械臂 + 自适应电动吸盘 | 海康 500 万彩色 2D 相机 + Intel RealSense D435 3D 相机 | DobotStudio Pro + DVS + MVS + VS2022 (C#) + VS Code (Python / PyQt5) | E6 六轴空间控制、D435 对齐深度滤波、最小二乘 Z 轴映射标定、Tsai-Lenz 手眼变换 | **国赛一等奖（全国第二）×2**、国赛二等奖 ×1<br>**省赛一等奖（全省第一）×1**、省二 ×1、省三 ×3 |

---

## 2. 2026 赛季竞赛战绩与集训队荣誉

- **全国总决赛**：**国家一等奖 ×2（全国第二名）**、**国家二等奖 ×1**
- **四川省赛**：**省级一等奖 ×1（全省第一名）**、省级二等奖 ×1、省级三等奖 ×3

---

## 3. 硬件基座与软件开发栈

### 3.1 赛项核心规则边界（摘要自 [`2026规则.pdf`](2026/rules/2026规则.pdf)）

2026 赛项全面升级为 **六轴协作机械臂 + 2D/3D 异构视觉融合 + 离线端侧智能决策**：
- **三大递进任务**（评分验证时所有工件全程同时出现，自动顺序运行）：
  1. **任务一（2D 精密测量与字符/码识别）**：基于 2D 视觉标准平台识别道具几何尺寸、二维码与字符信息并实时输出；
  2. **任务二（2D+3D 未知高度工件定位与分类抓取）**：在工件外形、尺寸、颜色及 **高度未知** 的条件下，结合 3D 视觉系统解算空间 Z 坐标，引导六轴机械臂吸盘精准抓取与分类移放；
  3. **任务三（端侧深度学习图像模型分类）**：采集并微调单阶段检测网络，识别带不干胶图案的未知差异道具并自动分拣。
- **严苛时序与离线约束**：硬件装调限时 `30 min`（10 分），程序设计及软硬件联调 `≤ 150 min`，自动评分运行 `≤ 10 min (600 s)`（80 分）；赛场无云端网络，全栈计算与推理需在本地端侧离线完成。

### 3.2 硬件配置规范

| 子系统 | 型号 / 关键技术指标 | 在本系统中的角色 |
| :--- | :--- | :--- |
| **协作机械臂** | 越疆 **Dobot E6** 六轴桌面级协作机器人<br>（负载 `750 g` · 工作半径 `450 mm` · 重复定位精度 `±0.1 mm` · 最大速度 `0.5 m/s`） | 支持 TCP/IP V4 实时轨迹控制（`29999` 指令端口 / `30004` 状态反馈端口），负责观测位移动与三维空间抓放 |
| **末端执行器** | 自适应电动吸盘（自重 `250 g` · 负载 `700 g` · 真空度 `55 kPa` · 气流量 `2.0 L/min`） | 通过控制器 IO 信号实现稳定拾取与释放 |
| **2D 工业视觉** | 海康威视 `500 万像素`彩色工业相机<br>（`2592×1944 @ 31 fps` · `2.2×2.2 μm` · 动态范围 `> 60 dB`） | 承担高精度平面 XY 定位、几何尺寸测量、齿轮/缺陷检测、二维码及字符识别 |
| **3D 深度视觉** | **Intel RealSense D435** 深度相机<br>（主动红外立体声 · 深度视场 `86°×57°` · 全局快门 · 最小测距 `0.3 m`） | 输出 `1280×720 @ 30 fps` 对齐深度流，攻克任务二“高度未知工件”的精准 Z 轴提取与映射 |

### 3.3 软件与开发环境矩阵

- **机器人与视觉标准平台**：`DobotStudio Pro`、`DobotVisionStudio`、海康 `MVS`
- **上位机与工程开发环境**：`Visual Studio 2022`（C# 上位机监控界面开发） + `VS Code`（Python 3.12 主控算法、PyQt5 客户端与数学标定单元测试）
- **核心 Python 技术栈**（[`requirements.txt`](2026/d435-height-measure/requirements.txt)）：`pyrealsense2==2.58.3.10794`、`opencv-python==5.0.0.93`、`numpy==2.5.1`、`PyQt5==5.15.11`、`pyserial==3.5`

---

## 4. 系统总体架构与跨端数据流

2026 方案采用 **“2D 平面测量与标定 + 3D 深度高度提取 + E6 TCP/IP V4 运动控制”** 的双通道协同架构：

```mermaid
flowchart LR
    subgraph Vision["异构视觉感知层"]
        CAM2D["海康 500W 彩色相机<br/>(MVS 采集)"] --> DVS["DobotVisionStudio<br/>(省/国赛 .sol 方案 · XYR/尺寸/字符/缺陷)"]
        CAM3D["Intel RealSense D435<br/>(1280×720 RGB + 对齐深度)"] --> PY["Python PyQt5 客户端 (D435.py)<br/>三阶滤波 + 9×9 ROI 中位数 + Z 映射"]
    end

    subgraph Control["调度与控制层"]
        DVS <-->|"TCP :4001<br/>回传目标高度 Z"| PY
        PY <-->|"TCP :29999 / :30004<br/>(dobot_api_v4.py)"| E6["Dobot E6 六轴机械臂<br/>+ 自适应电动吸盘"]
        HMI["VS2022 C# 上位机 / DobotStudio Pro"] <-->|"TCP / Modbus / IO"| E6
    end
```

---

## 5. D435 三维测高与手眼标定核心算法

核心代码归档于 [`2026/d435-height-measure/D435.py`](2026/d435-height-measure/D435.py)（v6.0 Z-Only 工程精简版）与 [`dobot_api_v4.py`](2026/d435-height-measure/dobot_api_v4.py)，采用 **PyQt5 主界面 + 独立相机拉流线程 + 异步 TCP 通信队列线程 + 机械臂后台调度线程** 的多线程架构，彻底隔离硬件 I/O 阻塞。

### 5.1 RealSense D435 深度对齐与四重抗噪滤波链

针对工业反光工件及边缘空洞导致的深度跳变问题，`CameraWorker` 与交互选点模块构建了完整的抗噪流水线：
1. **硬件流对齐**：启动 `1280×720 @ 30 fps` 的 `Z16` 深度流与 `BGR8` 彩色流，通过 `rs.align(rs.stream.color)` 将深度帧逐像素对齐至彩色坐标系；
2. **RealSense 三级后处理链**：依次执行 **空间滤波**（`alpha=0.5`, 边缘保持阈值 `delta=20`）→ **时域滤波**（历史帧持续指数 `persistence=2`）→ **孔洞填充滤波**；
3. **9×9 ROI 空间中位数滤波**：点击目标点 `(px, py)` 时以 `ROI_HALF = 4` 提取 `9×9` 邻域有效深度像素，剔除 `0 / NaN / Inf` 后取中位数；
4. **物理量程异常拦截**：仅放行 `[100, 1500] mm` 区间内的有效深度（对应 D435 `0.3 m` 最小工作距离与桌面高度范围），异常反光或过近点直接拦截并告警，防止机械臂撞桌。

### 5.2 最小二乘 Z 轴线性映射标定（`ZMappingCalibrationDialog`）

为消除相机光学安装倾角、吸盘工具长度偏置与桌面基准差带来的系统误差，系统内置了可视化 **多点最小二乘线性回归标定器**：

$$Z_{\text{target}} = k \cdot Z_{\text{vision}} + b$$

- **一键采集双端真值**：在标定弹窗表格中直接读取当前 D435 ROI 原始深度 `Vision_Z` 与机械臂 `GetPose()` 实时 Z 坐标 `Robot_Z`；
- **回归质量实时评估**：利用 `np.polyfit(zv, zr, 1)` 求解斜率 `k` 与截距 `b`，计算均方根误差 `RMSE`、决定系数 `R²` 与最大残差极值点，并持久化保存至 [`config.json`](2026/d435-height-measure/config.json)；
- **现场实测标定记录**：5 组不同高度量块拟合结果实测为 `k = -0.8663925`，`b = 393.012 mm`。

### 5.3 Eye-in-Hand 手眼标定与运动学坐标变换（`_test_math.py`）

针对眼在手上（Eye-in-Hand）配置下的六轴空间坐标转换，[`_test_math.py`](2026/d435-height-measure/_test_math.py) 提供了经独立单元测试验证的纯 NumPy/OpenCV 刚体数学库 `CalibrationMath`：

$$P_{\text{base}} = T_{\text{base\_end}} \cdot T_{\text{end\_cam}} \cdot P_{\text{cam}}$$

- **多约定欧拉角矩阵引擎**：支持 `sxyz`、`rzyx`、`rxyz`、`rzyz` 等 **9 种内外旋欧拉角约定** 与 `3×3` 旋转矩阵的精确互转；
- **Tsai-Lenz 手眼方程求解**：基于多组机械臂末端位姿 $A_i$ 与标定板位姿 $B_i$ 构建相对运动约束 $A_j^{-1} A_i X = X B_j^{-1} B_i$，通过轴角旋量线性方程求解 `R_end2cam` 与 `t_end2cam`，并输出重投影误差（详见 [`auto_calibration_result.json`](2026/d435-height-measure/auto_calibration_result.json)）。

### 5.4 Dobot E6 TCP/IP V4 自动化调度与观测位管理

- **固定俯视观测位 (`observe_pose`)**：支持在 UI 上一键读取或修改 E6 六维拍照姿态 `[-17.17, -213.67, 390.0, -180.0, 0.0, 46.043]`；点击「回到观测点」时由 `MoveToPoseWorker` 后台线程下发 `MovJ` 并轮询 `robot_mode` 直至到位确认；
- **非阻塞 TCP 断线自动重连**：`TcpClientWorker` 基于 `Queue` 异步发送 UTF-8 格式化高度 `Z`（默认对接 2D 视觉服务端 `192.168.5.11:4001` 或机械臂反馈端 `192.168.5.1:30004`），网络波动时按 `3 s` 间隔自动重连。

---

## 6. 系统配置与标定文件说明

### 6.1 [`config.json`](2026/d435-height-measure/config.json) 参数说明

| 字段 | 示例值 | 说明 |
| :--- | :--- | :--- |
| `observe_pose` | `[-17.17, -213.67, 390.0, -180.0, 0.0, 46.043]` | E6 固定俯视拍照位姿 `[X, Y, Z, Rx, Ry, Rz]`（mm / deg） |
| `tcp_length_mm` | `0.0` | 吸盘工具长度补偿（若已在控制器 `SetTool` 标定则为 `0.0`） |
| `z_map_k` / `z_map_b` | `-0.8663925` / `393.01218` | 最小二乘 Z 轴高度映射斜率与截距 |
| `calibration_points` | `[[379.0, 64.9], ...]` | 历史标定采样点对 `[Vision_Z, Robot_Z]` |

### 6.2 2D 视觉标定与现场实测样例（[`vision-dvs/`](2026/vision-dvs/)）

- **省赛视觉资产**（`vision-dvs/provincial/`）：包含 [`RAICOM2026-Provincial-DVS-Solution.zip`](2026/vision-dvs/provincial/RAICOM2026-Provincial-DVS-Solution.zip)（完整 `6.sol` 工程与参数）与 [`标定文件.xml`](2026/vision-dvs/provincial/标定文件.xml)；
- **国赛视觉资产**（`vision-dvs/national/`）：包含 [`RAICOM2026-National-DVS-Solution.zip`](2026/vision-dvs/national/RAICOM2026-National-DVS-Solution.zip)（国赛现场 `8.20.sol`）、[`机械臂标定工具.xml`](2026/vision-dvs/national/机械臂标定工具.xml)、[`单位转换.iwcal`](2026/vision-dvs/national/单位转换.iwcal) 以及覆盖齿轮识别、尺寸测量、缺陷检测、字符/二维码识别的 `output_samples/*.txt` 实测数据。

| 省赛标定工件采样 | 国赛棋盘格手眼标定现场图 |
| :---: | :---: |
| ![省赛采样](2026/assets/provincial_sample_1.jpg) | ![国赛标定板](2026/assets/national_scene.jpg) |

---

## 7. 环境部署、单元测试与真机联调清单

### 7.1 Python 环境安装与离线自检

```powershell
# 1. 创建并激活 Python 3.12 虚拟环境
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. 安装依赖
pip install -r 2026/d435-height-measure/requirements.txt

# 3. 运行手眼标定与旋转矩阵数学单元测试
python 2026/d435-height-measure/_test_math.py

# 4. 启动 D435 三维测高与通信主程序
python 2026/d435-height-measure/D435.py
```

### 7.2 赛场 30 / 150 / 10 分钟标准化联调清单

1. **硬件装配（30 min）**：核查 E6 底座紧固、电动吸盘气密性、海康 2D 相机定焦/光源亮度与 D435 USB 3.0 线缆连接；确保 PC 有线网口与机械臂（`192.168.5.1`）、2D 视觉主机（`192.168.5.11`）处于同一静态网段。
2. **软硬件联调（150 min）**：
   - 使用 **RealSense Viewer** 验证 D435 RGB/Depth 流与序列号后关闭 Viewer（避免端口独占）；
   - 解压对应赛季 DVS 方案 `.sol`，加载相机标定文件并测试任务一尺寸/字符/二维码识别；
   - 在 `D435.py` 中示教并保存 `observe_pose`，使用至少 5 个不同高度基准块执行 `Z轴快速标定` 验证 `RMSE` 误差；
   - 先空跑（关闭吸盘）验证 `MovJ` 轨迹与 Z 轴下降安全余量，再进行真件抓放联调。
3. **自动运行（10 min）**：裁判摆件计时开始后单次触发自动运行，全程禁止人工干预，通过 PyQt5 日志栏与 2D/3D 双视口实时监控状态。

### 7.3 常见故障速查

| 故障现象 | 排查方向 | 解决措施 |
| :--- | :--- | :--- |
| D435 提示未就绪或黑屏 | USB 带宽不足或设备被占用 | 确认接入 **USB 3.0** 蓝色接口，关闭 RealSense Viewer 等第三方占用进程后重启 |
| 选点提示「深度无效或反光」 | 工件距离 `< 0.3 m` 或表面镜面反光 | 适当抬高 `observe_pose` Z 轴高度（> 300 mm），调整环形光源角度避免直反射 |
| TCP 连接 2D 视觉/机械臂超时 | 网段不一致或防火墙拦截 | 核对静态 IP（`192.168.5.x`）与端口（`4001` / `29999` / `30004`），放行 Windows 防火墙 |
| 抓取高度整体偏高或偏低 | `tcp_length_mm` 与控制器设置冲突 | 确认是否已在机械臂端启用 `SetTool`；重新执行 5 点最小二乘拟合更新 `k, b` |

---

## 8. 仓库目录索引

```text
.
├── LICENSE                                          # Apache-2.0 开源协议
├── README.md                                        # 本分支技术文档（2026 赛季）
└── 2026/
    ├── rules/
    │   └── 2026规则.pdf                             # 2026 RAICOM 视觉系统创新赛项官方规则
    ├── d435-height-measure/                         # D435 三维测高与 E6 运动控制核心工程
    │   ├── D435.py                                  # PyQt5 主程序（Camera/TCP/Move 线程 + Z 轴标定）
    │   ├── dobot_api_v4.py                          # Dobot E6 TCP-IP V4 控制与状态反馈 SDK
    │   ├── _test_math.py                            # Tsai-Lenz 手眼标定与欧拉角独立单元测试
    │   ├── config.json                              # 观测位姿、Z 轴映射系数 (k, b) 与采样点配置
    │   ├── auto_calibration_result.json             # 棋盘格 Tsai-Lenz 手眼标定外参矩阵
    │   ├── requirements.txt                         # Python 运行依赖清单
    │   └── files/                                   # 机械臂控制器/伺服报警码字典
    ├── vision-dvs/                                  # DobotVisionStudio 2D 视觉工程与标定资产
    │   ├── provincial/
    │   │   ├── 标定文件.xml
    │   │   └── RAICOM2026-Provincial-DVS-Solution.zip   # 2026 四川省赛完整 DVS 方案
    │   └── national/
    │       ├── 机械臂标定工具.xml
    │       ├── 单位转换.iwcal
    │       ├── output_samples/                      # 现场字符/二维码/尺寸/缺陷/齿轮输出样例
    │       └── RAICOM2026-National-DVS-Solution.zip     # 2026 国赛完整 DVS 方案
    └── assets/                                      # 省赛/国赛视觉采集与标定板现场实拍图
```
