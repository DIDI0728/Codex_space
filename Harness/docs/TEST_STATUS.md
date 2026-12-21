# A3-LIVE-01 · T3 · 2026-12-21

本机 Windows x64，Godot 4.8.stable.official.6b1d9928d，Compatibility/OpenGL 3.3，RTX 4060，Python 3.13.9，Pillow 12.3.0。影响涉及编辑器、原生实例、暂停输入和公共测试协议。原移动、碰撞、拾取规则、素材、动画定义未改。选择通关、键盘与独立按钮流程，未重跑原边界及漏收路线。未安装外部依赖或导出。

## 能力与证据

以下前缀在 Alpha3Demo/.ai_godot/runs/。编辑器目录保留按顺序编号的 request、reply、audit.json、engine.log 和写入前快照。原生用例保留 request.json、native.json、result.json、engine.log 及 PNG。原始 visual_review 不回写，AI 复核见下表。

|项目|状态|实测与边界|
|---|---|---|
|A3.1 读取|VERIFIED|live_d877 的 0.reply 读已有 38 节点，3.reply 读修改后 43 节点。live_66af 第二进程重新打开。live_eba8 复查最终 HBox、Theme、按钮 pressed→_resume、原图集和提示文字。实际调用编辑器 API，未目测 Inspector 界面。|
|A3.1 保护|LIMITED|未知操作返回 unsupported，只读进程 apply 返回 write_disabled。unit.log 中独立 Python 子进程退出、模拟超时、错误序号、路径和预算负例通过。未实测杀死 Godot、用户并发修改及超时中的保存。|
|A3.2 场景写入|LIMITED|live_d877 PID 7756，2.reply 确认版本 1→2，撤销移除新增实例并回读原文案，重做后 owner、文本检查通过，save_error 0。PID 32208 读回相同场景哈希。仅支持加一个实例并修改 Label，未实现通用删改移动。|
|A3.3 绑定|LIMITED|预制 pause.tscn 里的 Theme、Button.pressed 和现有 SpriteFrames 可查询。编辑器存入实例，点击确实恢复。未实现通用创建资源和连线命令。|
|A3.4 运行|LIMITED|独立 SceneTree 真实输入、日志、属性和连续 PNG。未从编辑器启停或附着到正在运行的游戏，未覆盖所有动作帧。|
|A3.5 MCP|UNVERIFIED|仅研究，无安装及调用。系统键鼠、手柄、跨平台、长稳、性能、发行 NOT RUN。存档、音频 N/A。|

## 本次用例

- 1797843761 自检及导入 PASS。1797844013 字面引用检查 5 文件 PASS。1797844088 inspect 暂停场景 1 连接、主入口 headless 120 迭代均 PASS。unit.log 24/24 PASS。最终检查未见新增引擎错误或警告。无 Git，源码与证据摘要见 evidence.json。
- A3-UI-01 首轮 1797843830 暂停逻辑 11/11，但 paused.png 视觉 FAIL，居中 VBox 遮挡中间平台和第三枚火种。保留 pause-before.tscn。改为底部锚定 HBox，移至操作提示上方同一区域，点击坐标随实际按钮移到逻辑 (270,251)。1797843912801399500 与 1797843919024890100 在 960×540、1440×810 各 11/11 PASS，逐张看过暂停图，平台、火种、焦点与文字可读。按键暂停后 A、R 未改变进度，点击恢复、再按 Esc 开关、R 重置。原始覆盖问题已修复。仅测试 16:9。
- 两组各 32 跑动帧与 4 暂停帧，通过 qa/check_pause.py 复核 PNG、连续 draw/physics、速度、0→1→2→3→4→5→0、暂停画面哈希不变。AI 查看两组 review.png 的全部角色局部，脚步交替且拾取后火种消失，未见串帧。定步捕获不能推断实时帧率。首次批处理参数被 PowerShell 展开成单字符，引擎未执行，改为数组后重跑。
- 1797843929105787800 route 定步 25/25 PASS，看过 review.png 的 8 幅全景，计数、门光、成功与重开一致。1797843934069305400 keyboard 实时 6/6 PASS，已看 keyjump.png。累计 53 项为本轮两种暂停、通关和实时键盘，区别于 A2 历史 53。追加总帧数上限和通信取消保护后，1797844090425628500 传 Label 到 trace，原始结果预期 FAIL，退出 1。1797844091986490400 定向复测 960 暂停 11/11 与连续帧校验 PASS，另查暂停图。
- 跨项目验证在 Harness/transfer/.ai_godot/runs。由 make_demo.py 生成，再复制同一 addons/ai_live 并在隔离工程启用。1797844039 scene-build qa/badge.json，live_be7e 添加 UI/Badge、修改标题，live_c979 重开读取 13 节点。live_72ad 重复请求返回 conflict、退出 1，核对 demo.tscn 哈希未变。1797844068712560600 ui_visual 2/2 PASS，实看 ui_clicked.png 有新标题、移动说明和 Clicked。此项为第二个验证工程，尚未验证第二款完整游戏。

## 复现

从 Alpha3Demo 运行，解释器和 GODOT_BIN 见 PROJECT_STATE.md。确认独占可信副本、无存档或外部服务。运行前核对工具哈希，命令按影响选取。

```powershell
$py = "$HOME/AppData/Local/Programs/Python/Python313/python.exe"
$env:GODOT_BIN = (Get-Item ../Godot*exe/*console.exe).FullName
$h = 'tools/ai_godot/harness.py'
& $py -B -m unittest discover -s tools/ai_godot/tests -v
& $py $h doctor
& $py $h import
& $py tools/ai_godot/live.py res://game/main.tscn --isolated
& $py $h check game/main.tscn game/pause.tscn game/pause.gd game/fox.tscn project.godot
& $py $h inspect game/pause.tscn
& $py $h smoke --frames 120 --test-data-safe
& $py $h play-test qa/pause.json --graphical --fixed-fps --resolution 960x540 --test-data-safe
& $py qa/check_pause.py (Get-ChildItem .ai_godot/runs/*_play_test -Directory | Sort-Object Name | Select-Object -Last 1).FullName 960x540
& $py $h play-test qa/pause.json --graphical --fixed-fps --resolution 1440x810 --test-data-safe
& $py qa/check_pause.py (Get-ChildItem .ai_godot/runs/*_play_test -Directory | Sort-Object Name | Select-Object -Last 1).FullName 1440x810
& $py $h play-test qa/route.json --graphical --fixed-fps --resolution 1440x810 --test-data-safe
& $py $h play-test qa/keyboard.json --graphical --resolution 960x540 --test-data-safe
& $py $h play-test qa/negative_trace.json --graphical --test-data-safe
```

最后一条是预期失败。review.ps1 仅用于本轮指定证据生成联系表。编辑器写入命令是在只读命令后加 --apply qa/hud_patch.json，仅用于新的未加 Pause 的 A3 副本。重现时在新目录从 CodexGame 取原 game/main.tscn，再带上 A3 其余源码，禁止覆盖现有工程。第二工程将场景和计划替换成 res://demo.tscn 与 qa/edit.json。

## A3-SAFE-02 · T3 · 2026-12-21

范围依据为共享编辑协议、外部资源保存和暂停交互。执行记录在 Safe02。isolated 是最终《渡火》预演，game/runs.json 对应 3×13 暂停、25 通关、6 实时键盘断言。每组 32 个跑动样本与 4 个暂停样本。960×720 窗口对应 960×540 内容区，纵向偏移 90。视觉审查见交付包 evidence/visual_review.json。isolated_suite 为后台小夹具，final/uid、verify/concurrent、verify/external 和 boundary 为专项验证。提交包 acceptance.json 为总索引。
原始失败保留。suite/uid 的保存重入崩溃增加防重入后重测，fixture 自动规范化触发额外配置变化后修正新夹具格式，运行中注入拼写修正。candidate 首轮 960 移动中断，另一次 4:3 将窗口误作内容区大小。隔离桌面后按窗口和视口分别验证，保留原运动与帧断言。无项目级全量、导出、多设备或保存函数内部中断测试。

