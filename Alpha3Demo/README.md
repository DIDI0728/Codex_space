# 渡火 · Alpha 3 开发副本
双击 Play.cmd。Esc 暂停或继续。[玩法和当前状态](docs/PROJECT_STATE.md) · [工具流程](docs/ai_harness/WORKFLOW.md)。下文保留 Alpha 2 的历史说明，当前以 Alpha 3 记录为准。

# Godot AI Harness V2.0 · Alpha 2

本地源码工具包 2.0.0-alpha.2。先读 [能力矩阵](docs/TOOLCHAIN_STATUS.md) 和 [变更](CHANGELOG.md)。使用全新目录做第 3 节验证。Windows 示例路径需替换。游戏项目内只合并所需文件，保留已有项目文档。无新授权或公开发布。

## 1. 使用方式（Windows 为主）

1. 解压到一个临时目录。将 `AGENTS.md`、`docs/`、`tools/ai_godot/` 合并复制到真实 Godot 项目根目录，与 `project.godot` 同级。先核对冲突、备份并合并已有 AGENTS.md/文档，不要无条件覆盖。工具包不包含引擎、Python 或第三方二进制文件。
2. 在项目根目录打开 PowerShell。安装 Python（若已有就直接用）；确认 `python --version`。Windows 也可把下面所有 `python` 替换成 `py -3`。将路径设置为你电脑上**实际存在**的 Godot 4 编辑器可执行文件；优先使用 Windows 的控制台版本 `*_console.exe`（若发行包提供），以便捕获日志。不要使用导出的游戏程序。
3. 仅在需要图片处理时安装 Pillow；已安装就跳过。以下安装命令由你授权后运行，不会由工具自动下载。

```powershell
$env:GODOT_BIN = 'D:\Godot\Godot_v4.x-stable_win64_console.exe' # 示例，换成真实路径
python --version
python -m pip install -r tools/ai_godot/requirements.txt
python tools/ai_godot/harness.py doctor
```

如果不想设置环境变量，可以每次在子命令之前加 `--godot 'D:\实际路径\Godot.exe'`。在 Linux/macOS 使用 `export GODOT_BIN=/实际路径/godot`；未做目标系统引擎实测。

4. 让具备本地工程文件、终端及图片查看权限的 AI 打开该目录，要求读取 `AGENTS.md` 和 `docs/ai_harness/WORKFLOW.md`，并运行 doctor。常规聊天只上传规范文件不会让 AI 获得本地控制能力。首次在临时验证工程中跑通 POC，再应用到真实工程。

## 2. 工具一览（表内状态为 Alpha 1 历史记录）

| 命令 | 真实用途 | 本次验证 |
|---|---|---|
| `doctor` | 文件读写、Godot 4 CLI 版本探测、Pillow RGBA 探针；其他能力默认 UNVERIFIED | Python 探针通过；Godot 不可用 |
| `scan` | 文件哈希、尺寸、透明度、完全相同资源候选、编号联系表 | PASS（合成 PNG，损坏文件） |
| `sprite-plan` | 指定网格切分、编号预览、透明边界、帧哈希、可编辑帧序/FPS/循环计划 | PASS（1×8 合成资源） |
| `sprite-build` | 原生 AtlasTexture + SpriteFrames + ResourceSaver 保存 `.tres`，重载检查 | NOT RUN（缺少 Godot） |
| `scene-build` | 白名单原生节点构建、设置 owner、PackedScene.pack/save 生成 `.tscn` | NOT RUN |
| `inspect` | 通过 SceneState 读取序列化节点、属性名、依赖及连接数量 | NOT RUN |
| `check` | 所选文本文件中缺失的字面量 `res://` 引用候选 | PASS（仅该规则） |
| `import` | 原生无头导入、记录输出 | NOT RUN |
| `smoke` | 无头启动冒烟，捕获日志和退出码 | NOT RUN |
| `play-test` | 独立场景、动作事件、坐标点击、等待物理帧、属性断言、图形截图 | NOT RUN |
| `make_demo.py` | 创建一个全新的临时验证工程（现有目录拒绝覆盖） | PASS（仅生成文件） |

上表的 PASS 不是对任意项目的测试保证。实际调用的结果依据本机 `result.json`、`native.json`、日志和图片。Python 17 个测试的原始记录见 `docs/ai_harness/VALIDATION.md`。

## 3. 建议先做一次独立工程验收

从解压目录运行（不要在原有 Godot 项目内部创建另一个工程）。使用一个尚不存在的目录：

```powershell
python tools/ai_godot/make_demo.py 'D:\GodotHarnessDemo'
cd 'D:\GodotHarnessDemo'
$env:GODOT_BIN = 'D:\Godot\实际Godot4控制台可执行文件.exe'
python tools/ai_godot/harness.py doctor
python tools/ai_godot/harness.py import
python tools/ai_godot/harness.py scan --directory assets
python tools/ai_godot/harness.py sprite-plan assets/demo_sheet.png assets/generated_frames.tres --rows 1 --cols 8 --animation walk:0:10:true
```

`sprite-plan` 打印实际 `plan.json`、`frames.png` 路径。AI 应打开 `frames.png` 逐帧检查（下标从 0 开始），检查实际动作/帧序/FPS；确认后编辑 plan 中 `review_status` 为 `REVIEWED`（这代表人或 AI 已看图，不是自动视觉结论）。以下 `<实际plan路径>` 替换为实际输出，不是字面量命令。

```powershell
python tools/ai_godot/harness.py sprite-build '<实际plan路径>'
python tools/ai_godot/harness.py scene-build qa/scene_spec.json
python tools/ai_godot/harness.py inspect qa/GeneratedPlayer.tscn
python tools/ai_godot/harness.py check demo.tscn player.gd qa/GeneratedPlayer.tscn
python tools/ai_godot/harness.py smoke --scene demo.tscn --frames 120 --test-data-safe
python tools/ai_godot/harness.py play-test qa/movement.json --test-data-safe
python tools/ai_godot/harness.py play-test qa/ui_visual.json --graphical --test-data-safe
```

demo 包含真正的 `.tscn`、`CharacterBody2D`、`AnimatedSprite2D`、`CollisionShape2D`、`StaticBody2D`、`CanvasLayer`、`Button`、`Label` 和编辑器可查看的信号连接。预置的 demo SpriteFrames 是静态样本，另生成的 `generated_frames.tres` 才是原生生成器验收对象。预期移动测试：角色从 x=70 移动到墙边并停止穿透，释放输入后 velocity.x≈0；UI 测试点击按钮，状态文字变成 Clicked，保存渲染截图。AI 仍需打开截图实际看图，人工审美验收不能自动替代。未运行不得标 PASS；任一命令失败先诊断，不要继续把下游结果标通过。

如需再次生成，换一个新的输出文件名/目录；工具拒绝覆盖原生成资源。使用临时工程而非真实玩家存档。`--test-data-safe` 是调用者确认已隔离测试存档/账号、已核对脚本副作用，不是沙箱保证；Linux 会额外尝试使用独立 XDG 目录，其他平台必须提前准备专用测试 profile/工程名。工程脚本可能读写任意其有权访问的文件或服务，**只运行可信项目**。

## 4. 真实项目用法

- 素材：`python tools/ai_godot/harness.py scan --directory assets`。联系表中的编号与 `asset_catalog.json` 一一对应。AI 必须逐批实际查看图片，按需打开原图和记录语义分类、方向、置信度。自动扫描只分析技术特征，不会把文件名猜测当识别结果。无法解码的 SVG/特殊格式需 Godot 或其他查看器补充。
- 动画：`sprite-plan <图> <新资源.tres> --rows 4 --cols 8 --animation walk_left:0:10:true --animation walk_right:1:10:true --animation walk_up:2:10:true --animation walk_down:3:10:true`。行列、方向和 10 FPS 都只是例子，实际从图片与玩法确定。生成的 JSON 支持修改每组 `frames`（全图从左到右再从上到下的零基索引）、fps、loop。规则网格仅覆盖无边距/间隔素材，不规则图不得强制切分；需要进一步手动/算法检测。必须重新审查任何计划变化；源图 SHA256 改变则拒绝生成。通过 `sprite-build` 生成后，AI 将新 `.tres` 绑定到现有节点/场景并验证实际播放，或使用 scene-build 创建新的节点骨架。旧资源替换仍走原工程的变更审查。
- 场景：`scene-build <spec.json>` 只新建简单 2D/UI 节点骨架。用 `inspect <scene.tscn>` 检查；需要业务脚本、信号、完整 UI 布局、继承场景或复杂资源时，按 V1.8 规范修改现有 `.tscn`/`.tres` 或使用已验证编辑器工具。不是通用任意工程编辑器。
- 测试：根据 T0–T4 选择测试范围，给受影响功能建立小型 JSON 场景测试。`play-test` 不启动生产主入口、不能模拟全部 OS 输入、不能控制外部窗口，也不支持任意脚本执行接口；涉及 autoload/跨场景/真实输入设备时应另行做集成实测。`--graphical` 需要真实可用的图形渲染环境。
- 证据：每次运行生成 `.ai_godot/runs/<时间戳_操作>/`，包含各自报告、日志、预览或截图。默认 `.gdignore` 防止 Godot 导入证据目录；自行在版本控制忽略 `.ai_godot/`，只将有复用价值的已审查报告复制至 `docs/`。工具和示例测试不是游戏运行功能，配置正式导出时排除 `tools/`、`qa/`、证据及不必要的设计资料，并实测包；当前未自动修改 export_presets.cfg。

## 5. 安全边界及后续阶段

- 无后台服务、无监听端口、无 MCP 自动安装、无全局 Autoload 注入、无远程命令执行接口。工具仅在显式调用时运行。
- Godot CLI 调用会启动可信工程代码，导入还可能执行项目的编辑器工具/插件；需要隔离验证和授权。关闭可能覆盖资源的正在编辑的场景，检查文件差异；不要同时运行多个写入任务。
- 命令返回码：0 表示命令定义范围通过/报告成功生成；1 表示检测失败或候选需复核；2 表示参数、环境或前置条件阻塞。doctor、scan、sprite-plan 的 0 不等于语义识别或游戏功能通过；原生结果须存在，错误日志和超时不能被退出码 0 掩盖。字面量检查可能误报或漏报。
- 本次没有完成直接操作已打开的 Godot 编辑器、完整资源视觉语义分类模型、通用自动化 UI 操作、全面质量检查器、构建发布工具或 MCP 集成。这些在本地 POC 完成后按需求新增。依赖评估见 `docs/ai_harness/ROADMAP.md`。



## A3-SAFE-02 受控预演

当前 Windows 工具入口和恢复方法见 [ADR](../Harness/docs/A3_SAFE_02.md)。使用直接图形程序作为 GODOT_BIN，safe_edit.py 的 plan 和 preview 分步执行。旧 live.py 写入已关闭。候选位于工作区 Safe02/isolated/project，游戏源码入口仍为 game/main.tscn。

