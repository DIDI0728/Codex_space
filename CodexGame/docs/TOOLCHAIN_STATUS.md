# Alpha 2 能力基线

2026-12-21，Windows x64，Godot 4.8.stable.official.6b1d9928d，Compatibility / OpenGL 3.3，RTX 4060。Python 3.13.9，Pillow 12.3.0。独立工程 Alpha2Demo，验证项目 Ember Ferry Alpha2，均无存档读写、账号或外部服务。Windows 正常用户环境会写入 Godot 配置与日志。沙箱环境首次导入无法创建 AppData 目录。自动审批后的正常执行已复测。doctor 仅验证读写、版本与 RGBA，实际能力按 [验证报告](ai_harness/ALPHA2.md) 和 [证据索引](ai_harness/evidence.json) 判断。

## 本机复跑

在 CodexGame 的 PowerShell 中运行，固定使用已查到的解释器。默认 python 是商店别名，py -3 未找到注册解释器。

```powershell
$py = "$HOME/AppData/Local/Programs/Python/Python313/python.exe"
$env:GODOT_BIN = (Resolve-Path '../Godot_v4.8-stable_win64.exe/Godot_v4.8-stable_win64_console.exe').Path
$h = 'tools/ai_godot/harness.py'
& $py $h doctor
& $py $h scan --directory Resource --zip
& $py $h import
& $py $h inspect game/main.tscn
& $py $h play-test qa/route.json --graphical --fixed-fps --test-data-safe
```

按影响替换为 edge、locked 或 keyboard。键盘用例也可去掉 --fixed-fps 按实时运行。仅在复核存档与副作用后使用 --test-data-safe。复跑会新建证据，不自动更新旧审查结论。首次部署的独立 Demo 内保留原始 Alpha 1，当前项目才是 Alpha 2。直接游戏用 Play.cmd，无 Python 依赖。未做其他引擎版本、系统或发行环境保证。

