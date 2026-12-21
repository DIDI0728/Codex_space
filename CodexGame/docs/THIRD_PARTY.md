# 依赖与素材准入 · 2026-12-21

## Fantasy Knight v1 只读核验

用户提供 Resource/FreeKnight_v1.zip，505684 字节，SHA-256 为 133FFD63F05C2D0AF6620C5C6A78C198E6C1209CA601A6A7EC35EA10F88B8A8B。包内无单独许可证文本。作者 aamatniekss 的 [下载页与许可](https://aamatniekss.itch.io/fantasy-knight-free-pixelart-animated-character) 列出了同名约 493 kB 文件、外观与动作规格。文件名、大小和内容相符，未取得作者发布的哈希独立比对。

页面允许免费及商业项目和修改，署名可选，禁止单独转售、再分发（含 NFT、图片及素材合集），并写明 “The assets can't be used in AI creations.” 对本次 AI 自主制作采取保守处理。仅核验用户提供的文件，不接入游戏、不训练模型、不再分发。若将来希望使用，先取得作者明确覆盖相应用途的授权并更新记录。Resource/.gdignore 隔离导入，不构成发行包检查。原包和 .ai_godot 中的本地审查图不得随工程公开。

## 已有工具

- Godot 4.8.stable.official.6b1d9928d，Windows x64，项目运行及验证，取自同级引擎目录。[Godot 许可说明](https://godotengine.org/license/)。未分发引擎，将来发布前另核对 MIT 和随附第三方声明。
- Python 3.13.9 和 Pillow 12.3.0，仅开发期 CLI、原创建图、扫描和测试，沿用本机安装和原 requirements.txt。[Python 许可](https://docs.python.org/3/license.html)及 [Pillow 许可](https://pillow.readthedocs.io/en/stable/about.html#license)。未安装或升级依赖。运行时字体调用 Windows SystemFont，不复制字体文件。
- AI Harness 为现场源码，原版及哈希见 ../Alpha2Evidence。维护任务 A2，恢复时按 baseline.csv 核对差异并从快照逐项合并。无新插件、端口或全局 Autoload。可独立移出开发工具和 QA 后保留游戏入口、game、art。无额外下载。

