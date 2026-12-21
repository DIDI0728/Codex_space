# A3-LIVE-01 · 2026-12-21 · 2.0.0-alpha.3-dev

目标为 Windows 4.8、Compatibility，复用独立副本验证编辑器和运行时。暂定功能为随时暂停观察落点，Esc 继续或点击继续。保持收集、失足和胜利规则，暂停时不移动或重开，恢复后 R 有效。复用原生 ui_cancel、SceneTree.paused、Always Control 与 Button.pressed，独立 game/pause.tscn 实例挂在已有 HUD。原图集 6×4 右向纸狐、落日湖面、暗紫平台、橙黄火种及鸟居已查看联系表和开局大图。保留原像素比例与 canvas_items，菜单用暗紫、暖白、金色焦点、中文系统字体，容器居中。无新增外部素材。

依据为本机 Alpha2Evidence/api/doc/classes 与 [EditorPlugin](https://docs.godotengine.org/en/4.8/classes/class_editorplugin.html)、[EditorInterface](https://docs.godotengine.org/en/4.8/classes/class_editorinterface.html)、[EditorUndoRedoManager](https://docs.godotengine.org/en/4.8/classes/class_editorundoredomanager.html)、[PackedScene](https://docs.godotengine.org/en/4.8/classes/class_packedscene.html)、[ResourceSaver](https://docs.godotengine.org/en/4.8/classes/class_resourcesaver.html)、[暂停](https://docs.godotengine.org/en/4.8/tutorials/scripting/pausing_games.html)。按 [GDQuest 隔离试验经验](https://www.gdquest.com/library/modular_game_architecture/) 保留原项目。已有 CLI 只能生成新场景或读序列化状态。选择独立进程、项目内临时文件、串行小请求，普通启动不监听。用编辑器历史将实例 owner 和 Label 文案编为一次撤销，保存前检查未保存状态、路径与版本，禁止通用脚本执行。

候选仅检查 main 相关源码，未固定提交、安装、运行或完成安全审计。
- [fernforestgames](https://github.com/fernforestgames/mcp-server-godot-editor) 面向 4.5，[MIT](https://github.com/fernforestgames/mcp-server-godot-editor/blob/main/LICENSE)。[运行侧](https://github.com/fernforestgames/mcp-server-godot-editor/blob/main/addons/mcp-server-godot-editor/engine_server.gd) 通过 EngineDebugger 分发截图、输入与节点交互，入口鉴权未核实。SOURCE_REVIEWED 局部。
- [OREBRON](https://github.com/OREBRON/godot-mcp) 的 [0.1.0 插件入口](https://github.com/OREBRON/godot-mcp/blob/main/addons/godot_mcp/plugin.gd) 串行处理和本地端口、令牌文件，Windows 继承目录权限，另需外部程序。SOURCE_REVIEWED 局部，LICENSE 未核实，禁止引入。
- 当前不需新增依赖或端口，保留 Python CLI 和原生 runner。T3 验证独立图形编辑器读树、拒绝非法请求、超时、撤销与重做、保存后新进程重读、连续渲染与属性、暂停重复开关和原通关路径。无发行、系统输入或 MCP 声明。
