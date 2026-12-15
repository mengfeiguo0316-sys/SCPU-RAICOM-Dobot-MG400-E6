<div align="center">

# RAICOM 睿抗机器人开发者大赛 · 双目视觉与滑轨协同分拣系统（2025 赛季）

**基于 Dobot MG400 × 伺服滑轨 × 双工业相机 × C# WinForms 上位机 × YOLOv8 × Lua 的闭环智能制造工作站**

[![Competition](https://img.shields.io/badge/RAICOM-CAIM_工程创客赛道-1E88E5?style=for-the-badge)](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2025)
[![Awards](https://img.shields.io/badge/2025_战绩-国赛一等奖_|_国赛二等奖-E53935?style=for-the-badge)](#2-2025-赛季竞赛战绩与集训队荣誉)
[![Robot](https://img.shields.io/badge/Robot-MG400_+_定制伺服滑轨-00897B?style=for-the-badge)](#3-硬件架构与网络通讯拓扑)
[![HMI](https://img.shields.io/badge/HMI-VS2022_C%23_WinForms-68217A?style=for-the-badge)](#5-上位机软件与深度学习集成-c--yolov8)
[![Vision](https://img.shields.io/badge/Vision-海康彩色_%2B_黑白双相机_%2B_DVS_V4.1-FB8C00?style=for-the-badge)](#4-双工位闭环工艺流程与-lua-控制)

**分支切换：**
[`2024`（MG400 + DVS + LabVIEW）](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2024) ·
[`2025`（当前：MG400 + 滑轨 + 双相机 + C# + YOLOv8）](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2025) ·
[`2026`（Dobot E6 六轴 + 2D + RealSense D435 + PyQt5）](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2026)

**团队协作：** [《集训队 Fork 与 PR 提交流程指南（CONTRIBUTING.md）》](CONTRIBUTING.md)

</div>

---

## 1. 集训队三年技术演进总览（2024 – 2026）

本仓库沉淀智能网联集训队连续三年参加 **RAICOM 睿抗机器人开发者大赛（CAIM 工程创客赛道）** 的系统方案与全套工程源码，实现 **连续三年斩获全国一等奖**。

| 赛季分支 | 核心机械臂与执行硬件 | 视觉感知单元 | 软件与开发技术栈 | 关键技术突破 | 集训队真实战绩 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **[`2024`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2024)** | Dobot MG400 套件（气泵吹/吸 IO 控制） | 海康威视彩色工业相机 | DobotStudio Pro + DobotVisionStudio + MVS + LabVIEW | 多模态模板匹配、仿射坐标变换、几何亚像素测量、LabVIEW 人脸鉴权交互 | **国赛一等奖（全国第二）×1**、国赛二等奖 ×1<br>**省赛一等奖（全省第一）×1**、省二 ×1、省三 ×1 |
| **[`2025`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2025)** | Dobot MG400 + 定制伺服滑轨 + 迷你气泵盒 + 千兆交换机 | 海康彩色相机（俯视）+ 黑白工业相机（仰视） | DobotStudio Pro V2.8 (Lua) + DVS V4.1.1/4.1.2 + MVS + VS2022 (C#) + YOLOv8 | 滑轨拓展作业半径、双工位二次复检闭环、防堆叠网格回收、C# 上位机集成 YOLOv8 推理 | **国赛一等奖 ×1**、国赛二等奖 ×1<br>省赛二等奖 ×2、省赛三等奖 ×1 |
| **[`2026`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2026)** | Dobot E6 六轴协作机械臂 + 自适应电动吸盘 | 海康 500 万彩色 2D 相机 + Intel RealSense D435 3D 相机 | DobotStudio Pro + DVS + MVS + VS2022 (C#) + VS Code (Python / PyQt5) | E6 六轴空间控制、D435 对齐深度滤波、最小二乘 Z 轴映射标定、Tsai-Lenz 手眼变换 | **国赛一等奖（全国第二）×2**、国赛二等奖 ×1<br>**省赛一等奖（全省第一）×1**、省二 ×1、省三 ×3 |

---

## 2. 2025 赛季竞赛战绩与集训队荣誉

- **全国总决赛**：**国家一等奖 ×1**、**国家二等奖 ×1**
- **四川省赛**：省级二等奖 ×2、省级三等奖 ×1

---

## 3. 硬件架构与网络通讯拓扑

2025 赛季依据 [`2025规则.pdf`](2025/rules/2025规则.pdf) 与 [`通讯拓扑图.pdf`](2025/docs/design-report/通讯拓扑图.pdf)，在 MG400 本体基础上引入 **定制伺服滑轨** 与 **双相机双工位架构**（俯视检测区 1 + 仰视检测区 2），并通过非网管型千兆以太网交换机实现多端高实时 TCP 协同。

### 3.1 硬件平台清单

| 模块 | 配置与技术参数 | 工程作用 |
| :--- | :--- | :--- |
| **机械臂单元** | 越疆 Dobot MG400 四轴桌面工业机械臂 | 负责从上料/检测区 1 抓取、转运至检测区 2 仰视复检及最终多区装配 |
| **扩展线性轴** | 定制伺服滑轨 + 伺服驱动器（通过 `MovJExt` 联动） | 突破桌面四轴机械臂水平工作半径限制，连接检测区与远程装配工位 |
| **双视觉单元** | 视觉单元 1（海康彩色工业相机，俯视）+ 视觉单元 2（黑白工业相机，仰视）+ 光源控制器 | 检测区 1 负责颜色/形状/尺寸初检；检测区 2 负责工件底部二维码、条码、字符与边缘缺陷精检 |
| **气动执行器** | 迷你气泵盒（气压范围 `-70 ~ 110 kPa`） | 配合机械臂数字输出 `DO(1)` 吹气释放、`DO(2)` 真空吸附，完成零损伤抓放 |
| **网络总线** | 5 口 10/100/1000M 自适应千兆工业交换机 | 汇聚视觉主机、C# 监控上位机、机械臂控制器与网口工业相机数据流 |

### 3.2 多端 TCP/IP 通讯拓扑

```mermaid
flowchart TB
    SW["千兆工业以太网交换机"]
    CAM1["工业相机 1 (网口 · 检测区 1 俯视)"] <-->|"GigE Vision"| SW
    ARM["MG400 + 伺服滑轨 + 气泵盒"] <-->|"控制器网络"| SW
    SRV["TCP 服务端 · 视觉处理节点<br/>DobotVisionStudio V4.1.1 / 4.1.2"] <-->|"TCP/IP :3316 / :4001"| SW
    CAM2["工业相机 2 (USB 3.0 · 检测区 2 仰视)"] <-->|"USB 3.0"| SRV
    CLI1["TCP 客户端 1 · C# WinForms 上位机<br/>(MvCameraControl SDK + YOLOv8 推理)"] <-->|"TCP 实时报文"| SW
    CLI2["TCP 客户端 2 · DobotStudio Pro V2.8<br/>(Lua 主控调度脚本)"] <-->|"TCP 触发与坐标接收"| SW
```

---

## 4. 双工位闭环工艺流程与 Lua 控制

结合 [`工艺流程图.pdf`](2025/docs/design-report/工艺流程图.pdf) 与 [`国赛最终.lua`](2025/robot-lua/national/国赛最终.lua)，系统构建了 **“视觉触发 → 一区初筛 → 二区仰视精检 → 滑轨转运 → 分类装配 / 防堆叠回收”** 的全自动闭环流程。

### 4.1 工艺状态机流程

```mermaid
flowchart TD
    START([系统启动 & TCP 建链]) --> TRIG["Lua 发送 take1 触发检测区 1 拍照"]
    TRIG --> CHECK{是否有可用物料?}
    CHECK -- "class == none" --> IDLE["回待机点 P1 + 滑轨移至相机1点"] --> TRIG
    CHECK -- "class == JM" --> JOG["响应上位机 C# 手动微调指令 MovL(RelPoint)"] --> TRIG
    CHECK -- "检测到目标" --> ZOFF["按物料类别补偿抓取 Z 高度<br/>RelPoint(getpose, Offset)"]
    ZOFF --> PICK["滑轨到位 → 安全高度趋近 → MovL 下降 → DO(2,1) 吸取 → 抬升"]
    PICK --> SEC{是否需要二区复检?<br/>normal == shi}
    SEC -- 是 --> MOVE2["移至检测区 2 (P2) → 稳定延时 → 发送 take2 扫描底部字符/二维码"]
    MOVE2 --> JUDGE
    SEC -- 否 --> JUDGE
    JUDGE{最终合格仲裁}
    JUDGE -- "合格 (ok)" --> RAIL["滑轨联动至合格装配区 MovJExt"] --> ASM["路由至对应类别点 P4~P7 精准装配"]
    JUDGE -- "不合格 (ff)" --> RECYCLE["网格矩阵防堆叠回收<br/>RelPoint(P3, {-30*ap, -20*bp, 0, 0})"]
    ASM --> RELEASE["DO(2,0) 断真空 → DO(1,1) 吹气 300ms → 抬升归位"] --> TRIG
    RECYCLE --> RELEASE
```

### 4.2 机械臂 Lua 脚本核心工程特性

代码位于 [`2025/robot-lua/`](2025/robot-lua/)，涵盖省赛迭代版（`省赛1.0 ~ 省赛最终.lua` + DobotStudio Pro 工程文件）与国赛演进版（`国赛1.0 ~ 国赛最终.lua`、`国赛测试_全功能.lua`）：

- **结构化多段协议解析**：以逗号分隔解析 7 字段报文 `class,color,x,y,z,r,normal`，支持自动化分拣与 `JM` 远程手动微调双模式无缝切换；
- **工件自适应 Z 轴偏置**：依据识别类别与字符特征动态补偿吸盘抓取高度（例如 `Offset={0,0,-70,0}` / `-60` / `-90` / `-110`），兼顾不同厚度芯片与积木工件；
- **伺服滑轨同步联动**：通过 `MovJExt(pos, {SpeedE=200, AccE=200, SYNC=1})` 精准协调外部滑轨与四轴本体姿态切换；
- **防堆叠矩阵排布算法**：不合格回收区采用 `3×N` 步进偏移网格（`ap` 行步进 `-30 mm`，`bp` 列步进 `-20 mm`），彻底杜绝物料堆叠造成的赛项扣分项；
- **多类别装配路由表**：利用 `classname` 与 `classpose` (`P4~P7`) 数组映射，实现多种芯片/模块一键扩展装配点位。

---

## 5. 上位机软件与深度学习集成（C# + YOLOv8）

上位机源码位于 [`2025/hmi-csharp/`](2025/hmi-csharp/)，采用 **Visual Studio 2022 (.NET Framework 4.7.2, C# WinForms)** 构建，完整覆盖工业相机 SDK 拉流、双相机同步显示、TCP 全双工通讯、生产数据表格存档与本地深度学习模型推演。

### 5.1 版本演进与核心能力

| 工程目录 | 核心功能定位 | 关键技术实现 |
| :--- | :--- | :--- |
| [`provincial/睿抗机器人大赛`](2025/hmi-csharp/provincial/睿抗机器人大赛/) | 省赛基础监控端 | 集成 `STTech.BytesIO.Tcp` 客户端，实现视觉端通信联调与实时报文日志监视 |
| [`national/2025.8.1国赛练习1`](2025/hmi-csharp/national/2025.8.1国赛练习1/) | 国赛双相机采集版 | 调用海康 `MvCameraControl.Net` 枚举并同步驱动 **双路工业相机** (`qrsb` + `qrsb2`) 实时流展示与触发 |
| [`national/终版练习1.0`](2025/hmi-csharp/national/终版练习1.0/) | **国赛终版全功能监控中心** | 集成实时采图存档、1/2/7 段 TCP 协议解析、合格率计算、双表格归档、机械臂四轴微调及 **YOLOv8 推理引擎** |

### 5.2 核心源码亮点（[`Form1.cs`](2025/hmi-csharp/national/终版练习1.0/终版练习1.0/Form1.cs)）

- **海康 MVS SDK 多线程硬采与图像存档**：独立采集线程 `ReciveThreadProcess` 获取 `IFrameOut` 图像缓冲并渲染至 `PictureBox`，加锁克隆帧后调用 `SaveImageToFile` 自动导出 JPEG 存档图片；
- **智能生产看板与双表分类入库**：自动识别来自视觉端的多维度结果报文（7 字段主信息 + 1 字段合格判定 + 2 字段补充信息），实时统计总件数、不合格数与良率百分比，信息完备后自动路由写入合格表 `biaoge1` 或不合格表 `biaoge2` 并清空缓冲区；
- **人机协同机械臂点动控制**：界面集成 `X / Y / Z / R` 正负步进微调与一键触发 `take1`、`take2`、`none` 指令；
- **YOLOv8 深度学习跨进程推理与可视化**：通过 `ProcessStartInfo` 调用独立 Conda `yolov8` 虚拟环境执行推理脚本与 `best.pt` 权重，捕获标准输出 JSON 数组后借助 `Newtonsoft.Json` 反序列化 `yolov8jiancejieguo[]`，并使用 GDI+ 在界面图像上实时绘制红色检测框与中文/英文类别标签；
- **DVS 内部 C# 日期编码脚本**（[`DateParse.cs`](2025/vision-dvs/scripts/DateParse.cs)）：在 DobotVisionStudio 内部将 `YYYY/MM/DD` 字符串切分计算为整型时间戳 `year*10000 + month*100 + day`，供后续逻辑门快速完成保质期窗口比较。

---

## 6. 仓库目录索引与快速上手

### 6.1 目录结构

```text
.
├── LICENSE                                  # Apache-2.0 开源协议
├── README.md                                # 本分支技术文档（2025 赛季）
└── 2025/
    ├── rules/
    │   └── 2025规则.pdf                     # 2025 RAICOM 机器视觉系统创新赛项官方规则
    ├── docs/design-report/                  # 国赛系统设计说明书（含工艺流与通讯拓扑）
    │   ├── 程序设计报告.pdf
    │   ├── 工艺流程图.pdf
    │   └── 通讯拓扑图.pdf
    ├── robot-lua/                           # DobotStudio Pro V2.8 机械臂与滑轨 Lua 源码
    │   ├── provincial/                      # 省赛演进代码 (1.0 ~ 最终) 及完整工程包
    │   ├── national/                        # 国赛演进代码 (1.0 ~ 7.0, 最终, 全功能测试)
    │   └── snippets/                        # Jump / RelPoint / MovJExt 运动控制片段
    ├── hmi-csharp/                          # VS2022 C# WinForms 上位机源码工程
    │   ├── provincial/睿抗机器人大赛/
    │   └── national/
    │       ├── 2025.8.1国赛练习1/           # 双工业相机同步显示版
    │       └── 终版练习1.0/                 # YOLOv8 推理 + 表格归档 + 联调终版
    ├── vision-dvs/                          # 视觉方案与扩展脚本
    │   ├── scripts/DateParse.cs             # DobotVisionStudio 日期解析 C# 脚本
    │   └── RAICOM2025-Provincial-DVS-Solution.zip  # 2025 省赛 DVS 完整工程方案 (6.sol)
    └── mock-tasks/                          # 国赛集训模拟任务书与题型设计思路 (12 份)
```

### 6.2 调试与运行说明

1. **视觉工程加载**：解压 [`RAICOM2025-Provincial-DVS-Solution.zip`](2025/vision-dvs/RAICOM2025-Provincial-DVS-Solution.zip)，使用 **DobotVisionStudio V4.1.1+** 打开 `6.sol`，根据现场网段配置 TCP 通讯端口与触发关键字（`take1` / `take2`）。
2. **上位机编译运行**：使用 **Visual Studio 2022** 打开 [`终版练习1.0.sln`](2025/hmi-csharp/national/终版练习1.0/终版练习1.0.sln)，恢复引用依赖（海康 MVS 安装目录下的 `MvCameraControl.Net.dll`、`STTech.BytesIO.*.dll`、`Newtonsoft.Json.dll`），并将 `Form1.cs` 中的 `pythonlj`、`jiaobenlj`、`moxinglj` 与 `SaveImage` 路径调整为本机实际路径后编译运行。
3. **机械臂脚本部署**：在 **DobotStudio Pro V2.8** 中导入 [`国赛最终.lua`](2025/robot-lua/national/国赛最终.lua)，依据现场网口配置修改 `TCPCreate` IP/端口并完成 `P1~P7` 点位与滑轨位置示教。
