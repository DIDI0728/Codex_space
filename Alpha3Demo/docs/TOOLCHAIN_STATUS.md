# Alpha 2 历史实测与复验入口
Windows x64，Godot 4.8.stable.official.6b1d9928d，Compatibility，Python 3.13.9，Pillow 12.3.0。使用现有依赖，安装须用户授权。命令见包根 README 第 3 节。单测从包根运行 python -m unittest discover -s tools/ai_godot/tests -v。

|能力|状态|现场证据与限制|
|---|---|---|
|Python CLI|VERIFIED|[20 项含模拟进程](evidence/unit.log)|
|图集与生成|VERIFIED|[4 动画 24 格回读](evidence/atlas.json)，原图需人工或 AI 审查|
|原生场景|VERIFIED|[序列化检查](evidence/scene.json)，不展开实例，非实时编辑|
|实玩|VERIFIED|[历史实测摘要](evidence/cases.json)，定步 53，实时 6，另列 HUD 更新后用例。引擎内事件|
|引用与语义|LIMITED|仅字面引用候选，扫描需核对解码数、许可及实际画面|
|编辑器实时修改、MCP、系统输入、跨平台、导出|UNVERIFIED|此版本不提供保证|

证据选录用于追溯，游戏与素材不随包分发。原始失败包括第三枚拾取断言过早、漏收路线起跳过晚，修正时序后原胜负目标保留。边界裁切由半碰撞宽小于半画格宽引起，收窄可走边界后复测。迁移到其他项目重新运行相应用例。不得在有真实存档或未知脚本的项目直接测试。

## Alpha 3 开发状态
本地增量见 [能力矩阵与实测](../../Harness/docs/TEST_STATUS.md)。上表仅记录 Alpha 2。

## A3-SAFE-02 · Windows 4.8

|能力|范围|证据|
|---|---|---|
|预演与全目录清点|LIMITED · 可信本地工程，标签与单实例|isolated、isolated_suite/normal|
|异常拒绝|VERIFIED · 脏场景、运行中、断连、超时、冲突与过期计划样本|acceptance.json S03–S09|
|用户数据与图形验证|VERIFIED · 专用 APPDATA、哨兵、独立桌面和三种尺寸|S10、S11|
|外部资源自动采用、保存函数内部故障|UNVERIFIED|S02 仅拒绝，S09 仅调用前与返回后|

