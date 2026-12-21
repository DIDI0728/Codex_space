# Godot AI Development Harness V2.0

一套以真实游戏关卡验证的 Godot 开发工具。当前开发版本为 Alpha 3，已归档的可复用基线为 Alpha 2。

![渡火暂停与继续](Alpha3Demo/.ai_godot/runs/1797843912801399500_play_test/paused.png)

## 试玩《渡火》

用 Godot 4.8 导入 [Alpha3Demo/project.godot](Alpha3Demo/project.godot)，按 F5 运行。A / D 或方向键移动，空格或 W 跳跃。收齐三枚火种后穿过鸟居。Esc 暂停和恢复，R 重开。Windows 下的 Play.cmd 依赖本机同级引擎目录，仓库不包含引擎。

## 开发与复验

当前阶段 A3-SAFE-02 已提交审查。Windows 编辑器预演在新建副本中运行，使用独立桌面和测试用户目录。暂停标题的候选场景及 S01–S13 证据见审查包，试玩工程保留原版标题。

- [研发任务书](A3_SAFE_02_DEVELOPMENT_PLAN.md) · [安全预演与恢复](Harness/docs/A3_SAFE_02.md) · [审查包 ZIP](A3_SAFE_02_REVIEW.zip)
- 审查包 SHA-256 为 `af888b222b7ab21fb2fc8933f9e006f4f855300bde1ad8866a06bc40d4ce8c09`

- [项目进度](Harness/docs/PROJECT_STATE.md) · [编辑器方案](Harness/docs/ALPHA3.md) · [测试命令与证据](Harness/docs/TEST_STATUS.md)
- [Alpha 2 独立工具包](Harness/archive/Godot_AI_Harness_V2.0_Alpha2.zip) · [SHA-256](Harness/archive/Godot_AI_Harness_V2.0_Alpha2.zip.sha256) · [安装说明](Harness/archive/clean/README.md)
- [Alpha 3 工具](Alpha3Demo/tools/ai_godot) · [本地编辑器插件](Alpha3Demo/addons/ai_live) · [操作边界](Alpha3Demo/docs/ai_harness/WORKFLOW.md)
- [工程规范](Alpha3Demo/docs/standards/GODOT_AI_STANDARD.md) · [交接记录](Godot_Codex_Handoff/CODEX_HANDOFF.md)

当前工具链实测环境为 Windows x64、Godot 4.8、Python 3.13 和 Pillow 12。进入 Alpha3Demo 后可运行以下命令。请将 GODOT_BIN 指向本机 Godot 图形主程序，确保预演工具能直接追踪编辑器进程。编辑器写入只用于独占的可信副本。

```powershell
python -B -m unittest discover -s tools/ai_godot/tests -v
python tools/ai_godot/harness.py doctor
python tools/ai_godot/harness.py import
```

CodexGame 保存 Alpha 2 原版，Alpha2Demo 与 Harness/transfer 用于独立验证。历史记录中的本地路径及未上传状态以当时为准。公开快照保留可分享的测试证据，路径已脱敏，原始证据哈希对应本机原件。新增运行记录默认忽略。受限的骑士原图、其审查图、Godot 二进制、生成缓存及本机生成的引擎 API 参考未收录。依赖这些文件的原始归档审计脚本限本地运行。见[素材准入记录](CodexGame/docs/THIRD_PARTY.md)。
