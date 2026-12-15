# 智能网联集训队 · 仓库协作与 Fork 提交流程指南（CONTRIBUTING）

欢迎加入集训队代码仓库的共同维护！本仓库用于沉淀集训队参加 **RAICOM 睿抗机器人开发者大赛（CAIM 工程创客赛道）** 的历年源码、视觉方案、标定参数与赛题资产。

为了防止多人同时修改覆盖代码、不同年份分支互相串线、以及误传大文件或隐私信息，请**机械臂组、上位机界面组、视觉算法组**的队友以及**后续接力的学弟学妹**严格按照本指南通过 **Fork + Pull Request（PR）** 提交代码。

---

## 1. 先看懂仓库结构：按年份分分支，按方向分目录

### 1.1 分支约定（极其重要）

本仓库**没有 `main` 分支**，而是按赛季年份维护独立分支，彼此**互不合并**：

- [`2024`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2024)：MG400 + 海康彩色相机 + DVS + LabVIEW 赛季归档
- [`2025`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2025)：MG400 + 伺服滑轨 + 双相机 + C# WinForms + YOLOv8 + Lua 赛季归档
- [`2026`](https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6/tree/2026)（当前默认分支）：Dobot E6 + 海康 2D + Intel RealSense D435 + PyQt5 / VS2022 赛季归档
- `2027`+（未来新赛季）：由仓库管理员在新赛季开赛时以独立分支新建，切勿把新赛季代码提交到旧年份分支。

### 1.2 队内分工与对应修改目录

| 团队角色 | 核心负责内容 | 对应修改目录（以 `2025` / `2026` 分支为例） |
| :--- | :--- | :--- |
| **机械臂控制组** | DobotStudio Pro Lua 运动脚本、滑轨 `MovJExt`、E6 TCP-IP V4 控制 SDK、吸盘 IO 时序、观测位姿示教 | `2025/robot-lua/`<br>`2026/d435-height-measure/dobot_api_v4.py`<br>`2026/d435-height-measure/config.json` |
| **上位机界面组** | VS2022 C# WinForms 监控界面、PyQt5 主界面、TCP 收发线程、数据看板与表格归档 | `2025/hmi-csharp/`<br>`2026/d435-height-measure/D435.py`（UI 与通信模块） |
| **视觉算法组** | MVS 参数调优、DobotVisionStudio `.sol` 工程、C# 视觉脚本、D435 深度测高、手眼标定与 YOLO 模型训练脚本 | `2025/vision-dvs/`、`2026/vision-dvs/`<br>`2026/d435-height-measure/D435.py`（CameraWorker/标定）<br>`2026/d435-height-measure/_test_math.py` |
| **文档与赛题组** | 官方规则归档、系统设计报告、拓扑图/流程图、模拟训练题与 `README.md` 更新 | `*/rules/`、`*/docs/`、`*/mock-tasks/`、`README.md` |

> **跨端联调约定**：若需修改 **TCP 端口号、IP 地址、报文分隔符或指令关键字**（如 `take1`、`take2`、`JM` 或 `Z` 值格式），修改方必须在 PR 描述中明确标出**新旧协议对照**，并 `@` 对接组队友同步修改。

---

## 2. 队友提交代码的完整步骤（Fork + PR）

首次参与只需完成前两步，之后每次更新从第 3 步开始。

### 第 1 步：Fork 主仓库到你自己的 GitHub

1. 登录你自己的 GitHub 账号，打开主仓库：
   `https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6`
2. 点击右上角的 **`Fork`** 按钮。
3. **⚠️ 关键细节**：在创建 Fork 的页面中，**务必取消勾选 `Copy the 2026 branch only`**，这样 `2024`、`2025`、`2026` 三个分支才会全部同步到你的名下（只写 2026 的队友虽可不取消，但建议全量 Fork 方便随时参考历年代码）。
4. 点击 **`Create fork`**。

### 第 2 步：克隆到本地并绑定主仓库（`upstream`）

在本地打开终端（PowerShell / Git Bash / VS Code 终端），把 `<你的GitHub用户名>` 替换成你的实际用户名：

```powershell
# 1. 克隆你自己 Fork 出来的仓库
git clone https://github.com/<你的GitHub用户名>/SCPU-RAICOM-Dobot-MG400-E6.git
cd SCPU-RAICOM-Dobot-MG400-E6

# 2. 添加主仓库为 upstream（方便以后同步队友已合并的代码）
git remote add upstream https://github.com/mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6.git

# 3. 验证远程仓库配置（应同时看到 origin 和 upstream）
git remote -v
```

### 第 3 步：同步最新代码并新建个人工作分支

**永远不要直接在 `2026` / `2025` 分支上直接写代码**，每次新任务都要先同步主仓库最新进度，再拉出一条功能分支：

```powershell
# 以向 2026 分支贡献代码为例（若向 2025 贡献，把 2026 换成 2025）
git fetch upstream
git checkout 2026
git merge upstream/2026
git push origin 2026

# 新建你的功能分支（按角色+内容命名，见下方命名规范）
git checkout -b feat/2026-robot-pick-logic
```

**推荐分支命名规范**：

| 场景 | 分支前缀 | 示例 |
| :--- | :--- | :--- |
| 机械臂新功能 / 点位逻辑 | `feat/<年份>-robot-...` | `feat/2026-robot-e6-suction` |
| 上位机界面 / TCP 联调 | `feat/<年份>-hmi-...` | `feat/2026-hmi-csharp-ui` |
| 视觉工程 / 标定 / YOLO | `feat/<年份>-vision-...` | `feat/2026-vision-dvs-national` |
| 修复 Bug / 校准参数 | `fix/<年份>-...` | `fix/2026-d435-z-offset` |
| 补全文档 / 规则 / 题库 | `docs/<年份>-...` | `docs/2026-readme-faq` |

### 第 4 步：开发与提交前红线自检

编写或修改代码后，在 `git commit` 之前**必须逐条检查**以下 5 条红线：

1. **禁止提交编译产物与虚拟环境**：
   确认 `.gitignore` 正常工作，**严禁上传** `venv/`、`.vs/`、`bin/`、`obj/`、`__pycache__/`、`*.suo` 等自动生成目录。
2. **控制单文件体积（GitHub 限制 100 MB）**：
   - DobotVisionStudio 的 `.sol` 工程文件通常超过 100 MB，**务必压缩为 `.zip` 后再提交**（建议压缩后 `< 50 MB`；若仍超限，请联系仓库管理员上传至 GitHub Releases 并在 README 放链接）。
   - **不要上传** 录屏视频（`.mp4` / `.avi`）和大量原始未压缩 `.bmp` 样本图，如需配图请转为 `1600px` 宽度以内的 `.jpg` 或 `.png`。
3. **脱敏与隐私检查（重要）**：
   - 仓库内代码注释、文档、`.docx` 任务书属性、截图及 `README.md` 中**严禁出现学校全称、个人真实姓名、手机号、账号密钥**；
   - **禁止写死个人电脑私有绝对路径**（如 `C:\Users\张三\Desktop\...`），请使用相对路径或配置文件（如 `config.json`）。
4. **本地验证通过后再提交**：
   - 修改 `2026/d435-height-measure/` 数学或标定逻辑后，必须先运行：
     ```powershell
     python 2026/d435-height-measure/_test_math.py
     ```
     确保输出 `ALL TESTS PASSED!`。
   - 修改 VS2022 C# 工程后，确认 `Debug` / `Release` 下可正常生成 `.exe`，且不漏掉新增的 `.cs` / `.Designer.cs` / `.resx` 文件。
5. **只提交自己改动的文件**：提交前用 `git status` 检查变更列表，确认没有误改其他组的配置文件。

### 第 5 步：提交（Commit）并推送到你的 Fork 仓库

使用清晰的提交信息（格式：`<类型>(<模块>): <简短中文说明>`）：

```powershell
git status
git add <你修改的文件或目录>
git commit -m "feat(robot): 新增 E6 吸盘真空状态检测与超时保护"
git push -u origin feat/2026-robot-pick-logic
```

常用 `<类型>`：`feat`（新功能）、`fix`（修复问题）、`docs`（文档/规则更新）、`refactor`（重构优化）、`perf`（性能/精度调优）。

### 第 6 步：发起 Pull Request（PR）

1. 打开你自己的 GitHub Fork 仓库页面，点击顶部出现的黄色提示条 **`Compare & pull request`**。
2. **⚠️ 核对合并方向（最容易出错的一步！）**：
   - 左侧 **`base repository`** 选主仓库 `mengfeiguo0316-sys/SCPU-RAICOM-Dobot-MG400-E6`；
   - **`base` 分支** 务必选你对应的年份分支（例如你改的是 2026 赛季代码，**`base` 必须选 `2026`**；改 2025 的就选 `2025`）；
   - 右侧 **`head`** 选你自己的功能分支（如 `feat/2026-robot-pick-logic`）。
3. 按以下模板填写 PR 说明，便于队长 / 维护者快速 Code Review：

```markdown
### 变更说明
- 本次修改属于：[机械臂控制 / 上位机界面 / 视觉算法 / 文档整理]
- 对应赛季分支：[2024 / 2025 / 2026]
- 主要改动内容：
  1. ...
  2. ...

### 测试与验证情况
- [ ] 已在本地通过编译 / 单元测试（例如 `_test_math.py`）
- [ ] 已在真机（MG400 / E6 / D435）完成联调验证
- [ ] 无敏感信息（学校名、个人姓名、私有路径）及临时大文件

### 跨组协同提醒
- 是否修改了 TCP 端口 / 报文格式 / 坐标系约定：[否 / 是，请 @相关队友]
```

4. 点击 **`Create pull request`**，等待管理员审核（Review）并点击 `Merge pull request` 合入主仓库！

---

## 3. 不习惯命令行？VS Code / VS2022 图形化提交流程

如果你主要使用 **VS2022** 或 **VS Code** 编写界面或脚本，也可以全程点鼠标完成第 3~5 步：

1. 在 VS Code 左侧点 **源代码管理（Git 图标）** 或在 VS2022 顶部打开 **Git → 管理分支**；
2. 先对主分支执行 **拉取 / 同步**，再右键 **`新建分支`**（例如 `feat/2026-hmi-monitor`）；
3. 改完代码后在 **更改** 列表里检查文件（把多余的临时文件点「放弃更改」或加入 `.gitignore`）；
4. 填写提交信息（如 `feat(hmi): 新增双相机画面切换按钮`），点击 **提交并推送（Commit & Push）**；
5. 打开浏览器进入 GitHub 仓库页面，按上文 **第 6 步** 核对 `base` 年份分支后发起 PR。

---

## 4. 给学弟学妹的传承与新赛季建分支规范（2027+）

### 4.1 赛前快速上手路线

建议新队员按 **技术演进顺序** 逐分支阅读本仓库：
1. **先看 `2024` 分支**：理解最经典的 2D 视觉定位（标定转换 + 仿射变换 + 几何测量）与机器人基本抓取流程；
2. **再看 `2025` 分支**：重点学习**多机千兆交换机通讯拓扑**、双相机一/二区复检闭环、C# 上位机与深度学习（YOLOv8）集成、以及防堆叠矩阵排布；
3. **深入 `2026` 分支**：掌握六轴协作臂 **TCP/IP V4 实时控制**、**RealSense D435 对齐深度滤波**、**最小二乘 Z 轴线性映射标定**与 **Tsai-Lenz 手眼变换**。

### 4.2 下一届如何开启新赛季分支（如 `2027`）

新赛季启动时，由新一届集训队仓库管理员执行以下步骤创建干净的新年份分支（**不要从 `2026` 直接改名覆盖**，以免丢失历史归档）：

```powershell
# 1. 创建独立空历史分支 2027（不混入往年大文件历史）
git checkout --orphan 2027
git rm -rf .

# 2. 放入通用 LICENSE、.gitignore、本指南 CONTRIBUTING.md，新建 2027/ 目录与 README.md
git add .
git commit -m "chore(2027): initialize RAICOM 2027 season branch"
git push -u origin 2027
```

随后在 GitHub 仓库 **`Settings → Branches`** 中将默认分支切换为 **`2027`**，并在新 `README.md` 的「三年/历年演进总览表」中追加新赛季记录即可。

### 4.3 赛后 1 周内归档清单

每年省赛、国赛结束后，各小组负责人在 **1 周内** 联合提交一次终版归档 PR：
- [ ] **视觉组**：导出最终调试通过的 `.sol` 方案（压缩为 `.zip`）、标定 `.xml`/`.iwcal` 与实拍标定图；
- [ ] **机械臂组**：上传最终稳定运行的 `.lua` / Python 控制脚本与点位配置示例（去除现场临时测试文件）；
- [ ] **界面组**：清理 `.vs/`、`bin/`、`obj/` 后提交完整 `.sln` 源码工程（附第三方 DLL 依赖说明）；
- [ ] **全队复盘**：补全当年 `rules/` 官方规则 PDF、设计报告与 `README.md` 踩坑总结，为下一届学弟学妹留下一份可直接复用的实战资产。
