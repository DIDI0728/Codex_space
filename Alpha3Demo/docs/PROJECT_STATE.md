# 《渡火》Alpha 3 · 2026-12-21

运行 Play.cmd，A/D 或方向键移动，空格、W 或上键跳。收集三火到鸟居，失足保留进度。Esc 暂停，再按 Esc 或点击继续。游玩中按 R 重开。无存档、网络或音频。游戏不依赖编辑器插件。

[总状态与任务](../../Harness/docs/PROJECT_STATE.md) · [设计与选型](../../Harness/docs/ALPHA3.md) · [实测及命令](../../Harness/docs/TEST_STATUS.md)。源项目 CodexGame 中 docs/assets/runtime.json 对应未变的 9 张图，qa/fox_plan.json 为切分来源。只复制原创运行素材，未带入受限素材。

原 game/main.gd 与 fox.gd 不变，HUD/Pause 为 game/pause.tscn 的实例。场景内 Theme 管理菜单样式，脚本只拥有自己发起的暂停与恢复，内置 ui_cancel 处理 Esc。仅项目名和本地插件启用等编辑器配置发生变化，原画布、缩放、输入映射和渲染器保留。正式导出前排除开发插件、测试和证据，当前未做导出。
