# V2.0 Alpha 2 AI 执行约定

这是 V1.8 规范的工具实现附录，不替代其中的强制流程。首次进入项目读取本页和对应规范章节；按实际变更影响选择工具。以下命令从 project.godot 同级执行。

## 工具选择和证据

| 任务 | 调用 | 必须保存/核对 |
|---|---|---|
| 首次接入/环境改变 | `python tools/ai_godot/harness.py doctor` | 实际能力状态；缺口不得凭经验标 VERIFIED |
| 资源识别 | `... scan --directory assets` | asset_catalog、联系表、原图、语义人工/AI 审查结果、置信度 |
| 规则精灵图 | `... sprite-plan ...` → 逐帧查看 → `... sprite-build <plan>` | 行列、透明边界、顺序、速度、循环、源图哈希、原生重载报告 |
| 固定场景骨架 | `... scene-build <spec>` → `... inspect <scene>` | 实际 .tscn、节点及属性、引用；使用原生节点，脚本/信号另核对 |
| 资源和脚本检查 | `... check <变更文件...>`；必要时 `... import` | 字面引用候选的复核结论，Godot 日志；不当作完整 lint |
| 运行验证 | `... smoke --test-data-safe`；`... play-test <spec> --test-data-safe` | 隔离存档，日志、具体断言、失败原因、覆盖范围 |
| 视觉验证 | `... play-test <spec> --graphical --test-data-safe` | 实际 PNG 逐张查看；不能因生成文件就判视觉 PASS |

`...` 为上行命令前缀的简写，实际执行 `python tools/ai_godot/harness.py`。路径与 Godot 版本以项目实测为准；文档：`README.md`。

## JSON 约定（精简）

sprite plan：`image/output` 是项目相对路径或 res://；`rows/cols` 整数；`animations` 列表含 `name, fps, loop, frames`；`source_sha256` 与实际图片匹配，`review_status` 由真实审查填写。`sprite-plan` 自动生成其余字段。只允许新建 .tres。

scene spec 示例：

```json
{"output":"res://actors/player_shell.tscn","root":{"type":"CharacterBody2D","name":"Player","children":[{"type":"CollisionShape2D","name":"CollisionShape2D","properties":{"shape":{"type":"RectangleShape2D","value":[20,20]}}},{"type":"AnimatedSprite2D","name":"AnimatedSprite2D"}]}}
```

支持的节点白名单见 `native/bridge.gd`。`properties` 支持 JSON 基本值和明确类型描述：Vector2、Vector2i、Color（RGBA 数字）、StringName、NodePath、int、resource（res:// 已有资源）、RectangleShape2D、CircleShape2D。仅支持有限的常规属性，属性 setter 可能规范化值，回读不一致即失败；未实现脚本/信号连接生成、深度继承和复杂 3D。用真实 Godot 打开并检查场景；不要直接修正引擎报告来假装成功。

场景测试示例：

```json
{"scene":"res://demo.tscn","steps":[{"type":"action","name":"ui_right","pressed":true},{"type":"wait","frames":30},{"type":"action","name":"ui_right","pressed":false},{"type":"assert","node":"Player","property":"position","component":"x","op":"gt","value":100},{"type":"screenshot","name":"moved"}]}
```

`action` 注入 InputEventAction；`click` 在 root viewport 中按局部像素坐标点击（不等同于系统鼠标操作）；`wait` 1–600 物理帧；`assert` 比较节点属性（可选 Vector2 component=x/y），支持 eq/ne/gt/gte/lt/lte/approx（tolerance）；`screenshot` 需图形运行。至少一个真实断言，失败后剩余步骤未执行。每个测试最多 200 步，超时默认 120 秒，必要时在子命令前指定 `--timeout`。仅限隔离测试数据；若场景切换、复杂 UI 窗口、真实硬件输入、全局服务等超出当前 runner 能力，需额外真实集成用例，记录限制。

## 分级执行示例

- T1 替换图标：扫描/查看本次素材、检查引用、实际查看受影响 UI；不启动无关战斗。
- T2 新增角色：确认原生 CharacterBody2D、CollisionShape2D、AnimatedSprite2D 和 InputMap；配置帧资源并测试移动/碰撞/动画。测试报告中需区分已生成、已加载和实际交互/视觉验证。
- T3 公共资源或共享公式：结合实际依赖扩大测试范围，现有工具不自动推导所有依赖。记录人工/AI 审查。
- T4 发布：仍依 V1.8 完整门禁。当前工具未实现打包验收，不得标完成。

## Alpha 2 现场扩展

- scan --directory Resource --zip 在内存解码一层 ZIP 成员，不落地解压。不传 --zip 时列出发现的包。超过 5000 成员、256 MiB 解压总量、32 MiB 单图等预算会拒绝。核对 decoded 与 images，并看各项状态。GIF 扫描记录多帧时长，默认缩略图仍仅首帧。
- sprite-plan 对小格做整数最近邻放大，sprite-build 记录 regions_verified。
- play-test 新增可选 --fixed-fps（60），以及 {"type":"key","name":"Space","pressed":true}。释放键另写 false。向 Godot 输入队列注入，逻辑码和物理码同值。操作和截图本身也可能推进帧。固定步长不代表实时性能。验证入口见 [能力矩阵](../TOOLCHAIN_STATUS.md)。


## Alpha 3 dev · 本地受控编辑与连续帧

仅在无并行操作的可信隔离工程，复制 tools/ai_godot 和 addons/ai_live，按授权启用此本地插件。make_demo.py 只复制 CLI，插件需单独接入。先导入，再运行 python tools/ai_godot/live.py res://game/main.tscn --isolated。按需附加 --apply qa/hud_patch.json，字段 scene、instance 为工程内已有 .tscn，parent、label 为相对节点路径，name 为新实例名，text 为新文字。只对未应用的场景使用一次。入口启动专用编辑器，在 .ai_godot/runs/live_* 内按序通讯。只读会验证写入被拒绝。无外部服务，普通打开无会话不轮询。仅处理受信任的工程、脚本和文件系统，同一用户的恶意进程不在隔离模型内。读取结果可能含界面文案，仅本地保留。超时或中断后先确认进程、脏场景与文件哈希，勿盲目重试或强关。保存失败保留编辑器及快照供复核。禁止将插件用于用户正在编辑的工程。

play-test 可加 --graphical --resolution 960x540 和步骤 {"type":"trace","node":"Fox/Sprite","name":"stride","frames":32}。只接受 AnimatedSprite2D，每段 1–60 帧，每场最多 120 个 trace 帧。记录位置、动画、帧号、暂停状态及视口截图。捕获会推进时间，优先用 --fixed-fps 做可复现的序列检查。仍需业务断言、检查原图及真实时间用例。截图写盘有开销，不作为性能基准。

保存前后对照场景及其共享外部资源清单，包括 .tres、.import、脚本与项目设置。4.8 编辑器保存场景可能补写外部资源 UID，即使场景内未直接修改该动画。记录首个差异、核对导入 UID 和完整资源内容，不得批量忽略 UID 变化。before.tscn 仅能恢复目标场景，需保留完整干净副本。
