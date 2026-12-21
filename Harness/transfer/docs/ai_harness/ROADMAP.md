# V2.0 工具链建设路线

当前 Alpha 1 采用 Python CLI + Godot 原生一次性 SceneTree 脚本（无服务端），原因是部署简单、显式调用、可审计、能保留编辑器可见原生资源；不要求为了自动化再维护一套游戏引擎。正式项目优先复用已有工具。

## 候选能力研究（DOC_REVIEWED，非安装/源码验证）

- Godot 官方命令行、SpriteFrames、AtlasTexture、PackedScene、ResourceSaver、Input、Viewport 是当前原生方案基础。版本必须对照本机 `--version` 后查询对应小版本。
- Godot MCP 候选：fernforestgames/mcp-server-godot-editor（文档描述 Godot 4.5 编辑器插件、运行游戏截图及输入）；OREBRON/godot-mcp（文档描述项目/节点/场景/游戏工具）。未验证版本、权限、许可或运行效果，不随包安装。选择前须检查实际仓库源码、LICENSE、固定提交/Release、端口鉴权、任意代码执行能力、写入边界、退出路径；先在临时工程 POC，禁止暴露公网。
- gdUnit4、GUT：后续复杂测试的候选，先对照 Godot 版本、许可证、现有测试及 CLI，当前没有引入。

参考资料（访问公开页面）：
- https://docs.godotengine.org/en/4.2/tutorials/editor/command_line_tutorial.html
- https://docs.godotengine.org/en/stable/classes/class_spriteframes.html
- https://docs.godotengine.org/en/4.3/classes/class_atlastexture.html
- https://docs.godotengine.org/en/stable/classes/class_packedscene.html
- https://docs.godotengine.org/en/4.2/classes/class_input.html
- https://docs.godotengine.org/en/4.2/classes/class_viewport.html
- https://docs.godotengine.org/en/4.2/classes/class_scenetree.html
- https://docs.godotengine.org/en/stable/tutorials/io/data_paths.html
- https://github.com/fernforestgames/mcp-server-godot-editor
- https://github.com/OREBRON/godot-mcp
- https://github.com/godot-gdunit-labs/gdUnit4
- https://github.com/bitwes/Gut

## 建设阶段与门禁

| 阶段 | 工作 | 出口条件 | 状态 |
|---|---|---|---|
| 2.0 Alpha 1 | CLI、环境自检、图片索引、切分计划、原生桥接、测试入口、验证样例 | Python 测试；原生代码等待本机验证 | Python PASS / 引擎 NOT RUN |
| Alpha 2 | 在用户本机同版本 Godot 完成独立 Demo POC | 导入、生成/重载 .tres/.tscn、移动碰撞、UI 点击、实渲染截图、差异审查全部实测 | 待执行 |
| Alpha 3 | AI 视觉观察和真实编辑器操作；评估 MCP/EditorPlugin | 实际读取素材、编辑已有场景、输入/截图/日志证据、权限与安全审查 | 待执行 |
| Beta 1 | 配置/质量检测及变更影响分析 | 全量变更数据规则检查、依赖复核、增量测试证据 | 待执行 |
| Beta 2 | 项目上下文辅助维护、构建与发布 | 真实项目接续、目标平台最终包测试及存档安全 | 待执行 |
| 2.0 正式 | 真实小型游戏完整开发验证及规范修订 | 可重复执行、重大缺陷关闭、实际玩家体验和交付门禁 | 待执行 |

没有预先安装任何第三方 MCP、Godot 编辑器插件或测试框架。没有承诺所有 Godot 4.x 小版本兼容；当前需要在真实环境完成兼容测试。

## 2026-12-21 现场状态更新

Alpha 2 已在 Windows Godot 4.8 完成独立 Demo 与小型游戏验证，详见 [选录与边界](../TOOLCHAIN_STATUS.md)。原表保留 Alpha 1 时点。已覆盖部分 Alpha 3 的离线视觉审查，尚未验证实时编辑器操作、跨版本兼容和发布。
