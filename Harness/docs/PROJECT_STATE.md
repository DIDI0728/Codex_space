# Harness V2.0 接续入口 · 2026-12-21

## GitHub 同步记录（本地）

用户确认替换公开仓库 [DIDI0728/Codex_space](https://github.com/DIDI0728/Codex_space) 的 main。已推送 [b5926ba](https://github.com/DIDI0728/Codex_space/commit/b5926ba7f4ad21e144b57a92fdb7fe2d7fba8c87)，父提交 [4a76d65](https://github.com/DIDI0728/Codex_space/tree/4a76d65295e5872e8f43cc83d898bce7f34c9d6f) 保留原 Blender 文件。远端完整树 20536263dc57f1839579574341bb6048cce97815 与本地提交逐项核对 881 个文件一致，原 18 个路径已移出 main 当前版本。同步副本中 Alpha3Demo 单测 24/24，未因同步重新运行游戏。下文未上传、无 Git 的描述属于同步前基线。

开发根仍为本地原工程，Git 工作树独立位于根目录下的 .github-sync，禁止直接全目录镜像或将其嵌套上传。新改动不会自动同步。后续先核实远端版本、用户改动及授权，再增量同步。公开副本含 README 和忽略规则，已替换本机路径，排除受限素材及审查图、Godot 引擎、缓存和本机 API 生成目录。历史哈希以本地原始证据为准。恢复旧版本须另获确认，不强推或改写历史。

从工作区根读取 Godot_Codex_Handoff/CODEX_HANDOFF.md、CodexGame/AGENTS.md 和 docs/standards/GODOT_AI_STANDARD.md（含 Alpha 2 补充）。无 Git 仓库，接手时未发现运行中 Godot。CodexGame、Alpha2Demo、Alpha2Evidence 和交接包只读保留。解释器用 $HOME/AppData/Local/Programs/Python/Python313/python.exe，GODOT_BIN 取同级引擎目录的控制台程序。

## A2-PACK · 本地复用验证完成

- Windows x64，Godot 4.8.stable.official.6b1d9928d，Python 3.13.9，Pillow 12.3.0。T3 针对独立安装与共享工具。archive/Godot_AI_Harness_V2.0_Alpha2.zip 和同名 .sha256，33 项逐字节解包比对，含 14 模板、生成器、测试与选录证据。无引擎、游戏业务、受限图像、真实存档或个人路径。未上传。只合并所需文件，先对比目标项目。回滚保留原工程或切回独立解压目录。
- 工作区根运行 python Harness/archive/audit.py 只读核对原工程，输出 archive/audit.json 和 alpha1-to-2.diff。参考 Alpha 1 25 项中 7 处变化，原 7 份在 Alpha2Evidence 可追溯。归档脚本 package.py 仅在没有同名包和 clean 目录时运行。命令与能力见 archive/clean/README.md、CHANGELOG.md 和 docs/TOOLCHAIN_STATUS.md。
- final.csv 差异为项目配置、进度和缺失的原素材 ZIP。实际项目保留 canvas_items HUD 修复，不回写旧证据。原 ZIP 本体核验 BLOCKED，未复原或重打包。解压目录路径及哈希 242/242 与索引吻合，120 对边界/长度匹配，原作者条款见 CodexGame/docs/THIRD_PARTY.md。旧 validate.py 依赖原 ZIP 且会改写历史记录，请用新审计入口。
- 历史证据在 CodexGame/.ai_godot/runs、Alpha2Demo/.ai_godot/runs。核对 28 份 result 及配套 native，旧索引 5 场 19 图哈希和步骤、后续 HUD 两场 12 图及步骤。原始失败、修正用例前缀和根因见 CodexGame/docs/ai_harness/ALPHA2.md。归档 cases.json 保留实际两次拾取失败，早期边界画面虽逻辑通过仍被判裁切。旧 53+6 与 HUD 25+11 不计作本轮重跑。
- 本次 clean 解压后运行 python -B -m unittest discover -s tools/ai_godot/tests -v，20/20 PASS，archive/clean-unit.log。make_demo.py ../fixture 后按 README 第 3 节，先 doctor、scan、sprite-plan，查看原图和 8 格联系图，确认脚步往复、重复姿态和 10 FPS 循环，将审核副本放在 qa/reviewed.json。import、sprite-build、scene-build、inspect、check、smoke 均 PASS，重读 8 region、4 节点。movement 加 --fixed-fps 5/5，x=70→132→230、释放归零，ui_visual 2/2。archive/fixture/.ai_godot/runs/17978435* 下原始证据，已看 1797843534506159000_play_test的 ui_clicked.png，墙、人、按钮和 Clicked 清晰。无新增引擎报错或警告。未验证全部动画帧实际播放、其他平台、性能、导出、发布。


## A3-LIVE-01 · 首轮切片验收通过，Alpha 3 IN_PROGRESS

- 活跃实现为 Alpha3Demo/tools/ai_godot 与 addons/ai_live。Harness/transfer 是第二个隔离验证副本，archive/clean 是 A2 解包快照，不在这些快照中继续开发。主线记录见 [设计、调研与暂定方案](ALPHA3.md)、[能力矩阵、用例和复跑命令](TEST_STATUS.md)、[证据哈希](evidence.json)。当前无额外安装、后台服务、提交或发布。
- [渡火副本](../../Alpha3Demo/docs/PROJECT_STATE.md) 可由 Alpha3Demo/Play.cmd 启动。Esc 暂停，点击继续或再次 Esc 恢复，游玩时 R 重开。T3 测试完成 24 项 Python 单测、两个独立工程编辑保存和重开、双尺寸暂停与连续帧、通关、键盘及负例。原生编辑写入范围仅限单个实例与 Label。无并发编辑安全保证。不要重复对已修改的主场景运行 --apply。
- 质量复核发现 Godot 保存场景时在副本 art/fox.tres 增补自身 UID 和贴图 UID。首次逐文件核对失败后检查差异，贴图 UID 与 fox.png.import 一致。index_evidence.py 精确验证这两处插入后其余字节不变，保留两份哈希；原图、导入设置、fox.tscn、运动和主逻辑均与原版一致。原版 main.tscn 与 live_d877 的 before.tscn 同哈希。A3 的 project.godot 只改工程名及启用本地自研插件。保留原始副本作为恢复点。证据索引拒绝覆盖，后续新阶段另存。
- 下一任务 A3-SAFE-02，先核对当前进程和 evidence.json，再从 Alpha3Demo 新建独占测试副本。将本次发现的外部资源连带写入纳入 live.py 预览与保存后差异报告，实测脏场景拒绝、传输中断和重开，避免丢失用户编辑。随后补受控节点移动与改名、资源和信号编辑、编辑器启停与运行观察。MCP 仍待准入，实际需要外部安装时再确认。未验证事项保持 TEST_STATUS 中的边界。

## A3-SAFE-02 · 2026-12-21 · 等待 ChatGPT 审查

当前接续从 [ADR](A3_SAFE_02.md)、[测试索引](TEST_STATUS.md) 末节、工作区 A3_SAFE_02_DEVELOPMENT_PLAN.md 和 A3_SAFE_02_REVIEW.zip 的 acceptance.json 开始。活跃开发目录 Alpha3Demo/tools/ai_godot 和 addons/ai_live。候选 Safe02/isolated/project 仅预演，禁止自动采用或向外推送。旧的 live --apply 已停用。使用独立桌面执行图形验证，避免在用户当前桌面循环打开 Godot。源码与工具文档更新使既有计划失效。后续需新计划和全新目录。此前记录中的“下一任务”属历史。

