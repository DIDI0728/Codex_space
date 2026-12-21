# 2.0.0-alpha.2 · 相对 Alpha 1
- scan 增加 ZIP 可选内存读取、解码预算和 GIF 时长。测试覆盖坏包、成员不落地、多帧及放大预览，17 → 20 项。
- sprite-plan 小格整数最近邻，sprite-build 重载逐帧核验源图、region 与 filter_clip。引擎验证需重新导入、切分和生成。
- play-test 支持 key 和 --fixed-fps。回归移动、UI 点击和实际游戏键盘输入。已知定步截图会推进时间。
- V1.8 现场补充与 14 模板。集成入口、流程和路线已适配独立归档。五个工具文件来自本地 Alpha 2，未带入游戏业务。

## 2.0.0-alpha.3-dev · 2026-12-21
新增 opt-in 编辑器实例放置和文本修改、撤销重做、重开校验，play-test 支持 trace 与 --resolution，补充按键释放和负例测试。Demo 暂停场景及实际用例见 docs/PROJECT_STATE.md。

## 2026-12-21 · A3-SAFE-02

开发版保留 2.0.0-alpha.3-dev。新增新副本预演、绑定审批、进程审计、故障验证、后台图形测试和 Windows 用户数据实测。旧 live 写入口关闭，详见 Harness/docs/A3_SAFE_02.md。

