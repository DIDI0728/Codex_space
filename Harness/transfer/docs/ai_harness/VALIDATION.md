# Alpha 1 本次构建验证

执行环境：Linux 容器，Python 3.13.5，已存在 Pillow。未接入用户 Windows 桌面。PATH 中没有 Godot 4 可执行文件；尝试访问官方 GitHub release 下载链接失败（DNS/访问不可用）。未安装引擎，未运行或解析验证 GDScript。实际引擎功能状态均为 NOT RUN/BLOCKED，不以 Python 测试代替。

运行 `python -m unittest discover -s tools/ai_godot/tests -v`：17/17 通过。测试在临时目录执行，覆盖合成图片和模拟进程报告，模拟进程不是真实 Godot 证据。

原始测试输出：

```text
test_demo_generation (test_harness.HarnessTests.test_demo_generation) ... ok
test_existing_ref (test_harness.HarnessTests.test_existing_ref) ... ok
test_exit_zero_with_errors_is_fail (test_harness.HarnessTests.test_exit_zero_with_errors_is_fail) ... ok
test_headless_visual_refused (test_harness.HarnessTests.test_headless_visual_refused) ... ok
test_missing_engine (test_harness.HarnessTests.test_missing_engine) ... ok
test_missing_native_report_fails (test_harness.HarnessTests.test_missing_native_report_fails) ... ok
test_missing_ref_candidate (test_harness.HarnessTests.test_missing_ref_candidate) ... ok
test_non_divisible_grid (test_harness.HarnessTests.test_non_divisible_grid) ... ok
test_overwrite_refused (test_harness.HarnessTests.test_overwrite_refused) ... ok
test_path_escape (test_harness.HarnessTests.test_path_escape) ... ok
test_plan_requires_review (test_harness.HarnessTests.test_plan_requires_review) ... ok
test_save_ack_required (test_harness.HarnessTests.test_save_ack_required) ... ok
test_scan_duplicates_and_semantics_not_invented (test_harness.HarnessTests.test_scan_duplicates_and_semantics_not_invented) ... ok
test_scenario_no_assert_refused (test_harness.HarnessTests.test_scenario_no_assert_refused) ... ok
test_source_change_refused (test_harness.HarnessTests.test_source_change_refused) ... ok
test_sprite_grid (test_harness.HarnessTests.test_sprite_grid) ... ok
test_timeout_fails (test_harness.HarnessTests.test_timeout_fails) ... ok

----------------------------------------------------------------------
Ran 17 tests in 2.097s

OK
```

原生待验证：bridge.gd 解析、导入、保存和重载 SpriteFrames/场景、原生节点属性、移动碰撞、按钮点击、实际渲染、真实项目集成和平台导出。Windows/macOS 实机均未测试。先按 README 独立工程步骤验收；发现不兼容时按工程规范采集日志、修复、定向复测。
