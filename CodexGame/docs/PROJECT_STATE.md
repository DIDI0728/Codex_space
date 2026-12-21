# Alpha 2 工作计划 · 2026-12-21

目标为本机 Windows 4.8.stable.official.6b1d9928d、Compatibility、480×270 整数缩放的单屏横版 T3 验证。保留 Alpha2Evidence/baseline.csv 和原工具快照。独立 Alpha2Demo 已验证桥接。后续依次核对资产、生成、实玩、失败复测、交接。无存档、联网、音频、导出或安装。

## 选型和验收
本机 --doctool 输出 ../Alpha2Evidence/api/doc/classes 下 CharacterBody2D、AnimatedSprite2D、Area2D、SpriteFrames、AtlasTexture XML。另查 [4.8 移动教程](https://docs.godotengine.org/en/4.8/tutorials/2d/2d_movement.html)。
现有包为横版单角色动作，缺地形和 UI，许可排除 AI 创作。只读核验后用原创纸狐、黄昏湖面、鸟居和浮台。重点验证待机、跑动、起跳、下落及朝向。玩家 game/fox.tscn 用 CharacterBody2D、矩形、move_and_slide、AnimatedSprite2D 和 art/fox.tres。game/main.tscn 固定 StaticBody2D 平台、Area2D 火种与出口、CanvasLayer HUD。主场景持有计数与胜负，玩家脚本负责运动。收三火归门，失足回起点保留火种，R 清空重试。检查双跳拒绝、平台侧阻、重复收取、到门缺火、通关冻结和重开。无时间惩罚，预留跳跃误差。按实际渲染复核 HUD 与反馈。

## 验证收尾

A2 本机 T3 验证已完成。主入口 project.godot，双击 Play.cmd。独立 Demo 与主项目分离。原包因 AI 创作条款未接入，详见 [许可](THIRD_PARTY.md)。测试结论及缺陷索引见 [Alpha 2 报告](ai_harness/ALPHA2.md)，[工具版本和命令](TOOLCHAIN_STATUS.md)，[原包与游戏资源](assets/README.md)。未发布、未安装、无 Git 提交。下一项可验证编辑器内修改、资源重载与跨尺寸显示。

## HUD 清晰度修复 · T2

用户在 1440×810 窗口看到中文笔画模糊。原 viewport 先把 11–18 px 的字体画在 480×270，再放大三倍。按 [Godot 4.8 缩放说明](https://docs.godotengine.org/en/4.8/tutorials/rendering/multiple_resolutions.html#stretch-mode) 仅将 project.godot 的 window/stretch/mode 改为 canvas_items，保留逻辑尺寸、整数缩放和最近邻。未更改素材、字体、碰撞与输入。

实测 .ai_godot/runs/1797842185170118500_play_test（route 25/25）与 1797842189832129500_play_test（edge 11/11）。12 张截图均为 1440×810，AI 查看全组联系表及原尺寸开局和胜利截图，计数、中文提示与操作说明笔画清晰，无裁切。落水复位与通关正常。其他窗口尺寸未测。此前 Alpha 2 报告与哈希保留为修复前基线。
