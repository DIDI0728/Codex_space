# ADR · A3-SAFE-02 · 2026-12-21

状态为提交审查。工具版本 2.0.0-alpha.3-dev，规范 V1.8。任务依据为工作区 A3_SAFE_02_DEVELOPMENT_PLAN.md。唯一安装来源为 Alpha3Demo 的 tools/ai_godot 和 addons/ai_live。安装清单见交付包 source_delta/install.json。原 Alpha 2 归档和 transfer 只读。隔离夹具按清单中的插件原件安装。

## 决策

1. 采用 plan 和 preview 两步。open x 生成新计划，摘要覆盖完整工程基线、事务、会话、目标、原始内容、操作与唯一允许文件。计划工具只接受可信本地输入，审批人应读计划并核对指纹。--trusted 表示已经审查脚本来源，摘要用于防止计划漂移，不能证明签署人身份。禁止自动采用结果。
2. safe_files 从项目根清点普通文件，排除顶层 .godot 及 .ai_godot/runs，拒绝链接、硬链接、重解析点、嵌套、插件配置歧义、原生扩展及已占用目录。显式新目录与 owner.lock 记录事务及 PID。旧目录永远不复用。专用进程退出后验证 Job 活动数归零，检查锁 PID 和事务再改名为 owner.released。进程仍可能存活或审计无法判定时保留隔离。外部编辑器不受此锁约束。
3. Windows 直接启动 Godot 图形可执行文件，工作目录内 APPDATA 和 LOCALAPPDATA，先由真实引擎报告 user:// 并写读一次性哨兵。编辑器 PID 与 Job Object 关联。命令行预演和图形回放在独立非输入 Windows 桌面中执行。background.py 使用私有桌面名和子进程校验，不切换用户当前桌面。隔离失败阻止启动。普通 Play.cmd 仍用于用户主动游玩。
4. 专用编辑器的文件消息逐号校验，计划哈希、会话、事务、PID、场景、根、协议版本和操作必须匹配。EditorPlugin 轮询扫描及导入状态，脏场景或运行态阻止动作。只允许场景根拥有的 Label，或受控添加一个实例并同步改 Label。EditorUndoRedoManager 创建单笔操作，在独占历史上撤销和重做，复核 owner、实例路径、文字与版本，再单独保存。Godot 保存进度可能触发嵌套处理帧，dispatching 在整个轮询期间阻止重入。
5. 保存前及重开前再次检查。安全入口分别记录保存进程退出后和重开退出后差异。依赖与 UID 仅读取辅助；任意未授权持久变化均阻断成功。外部资源需另行文件级授权和重新验证。只接受目标场景的单文件变化，仍需审查该文件的全部序列化差异。
6. 第一次运行态注入请求拼写错误已修复。注入仅由专用测试驱动开启。cancel 停止发新请求，插件仅撤销本次能核实版本的独占操作，遇外部脏编辑保留现场。超时结果独立于写盘事实。测试 kill 仅终止新建的专属 Job。异常保存中间点没有引擎内断点，本次在 save_scene 调用前和返回后丢弃答复。

## 运行与恢复

在 . 执行，先确认输出名未占用。用相同文件版本再生成计划，若已有改动需重新审批。
~~~powershell
$py = "$HOME/AppData/Local/Programs/Python/Python313/python.exe"
$env:GODOT_BIN = (Get-Item .\Godot*exe\*win64.exe).FullName
$entry = "Alpha3Demo/tools/ai_godot/safe_edit.py"
$hash = & $py -B $entry plan Alpha3Demo Alpha3Demo/qa/safe_label.json preview-new.json --trusted
Get-Content -Encoding UTF8 preview-new.json
# 核准后执行
& $py -B $entry preview Alpha3Demo preview-new.json preview-new --trusted --approve $hash --case S01
& $py -B -m unittest discover -s Alpha3Demo/tools/ai_godot/tests -v
~~~

恢复采用新的 plan、新事务和全新目录。核对原工程清单与历史 source_final 后再建。保留旧目录及失败证据。出现 INDETERMINATE 时先核对本次进程、活动数、未保存场景及锁，禁止自动复用、删锁或对用户工程回退。非 Windows、多用户对抗、文件系统检查与使用间的恶意替换、操作系统崩溃、多文件原子提交均在保证范围外。审批副本只读供用户与设计方审查。

## 依据和复核

保留已有桥接结构，使用本机 4.8 API。对照 [EditorInterface](https://docs.godotengine.org/en/4.8/classes/class_editorinterface.html)、[EditorFileSystem](https://docs.godotengine.org/en/4.8/classes/class_editorfilesystem.html)、[EditorUndoRedoManager](https://docs.godotengine.org/en/4.8/classes/class_editorundoredomanager.html)、[ResourceUID](https://docs.godotengine.org/en/4.8/classes/class_resourceuid.html)。额外第三方依赖为零。实际复现、失败与接受条件见交付包 acceptance.json。后续建议优先审查外部资源审批、运行态异常恢复和单文件内部差异，等待设计裁决。
