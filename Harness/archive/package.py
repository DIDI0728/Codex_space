"""Create a new local archive and a clean verification workspace, no overwrite."""
from audit import *
import re
audit()
bundle=out/'Godot_AI_Harness_V2.0_Alpha2.zip'
files={}
reference=next(Path('Godot_Codex_Handoff/reference').glob('*Alpha1.zip'))
with zipfile.ZipFile(reference) as z:
    check(digest(reference)==(out/'reference.sha256').read_text().strip(),'unexpected manifest source')
    for name in z.namelist():
        files[name]=(game/name).read_bytes()
def edit(name,f):
    files[name]=f(files[name].decode()).encode()
edit('AGENTS.md',lambda s:s.replace('Alpha 1','Alpha 2').replace('当前桥接仍须本机 Godot POC 验证','迁移后按本机实际环境复核桥接'))
edit('README.md',lambda s:'# Godot AI Harness V2.0 · Alpha 2\n\n本地源码工具包 2.0.0-alpha.2。先读 [能力矩阵](docs/TOOLCHAIN_STATUS.md) 和 [变更](CHANGELOG.md)。使用全新目录做第 3 节验证。Windows 示例路径需替换。游戏项目内只合并所需文件，保留已有项目文档。无新授权或公开发布。\n\n'+s[s.index('## 1.'):s.index('## Windows 实测')].replace('## 2. 工具一览','## 2. 工具一览（表内状态为 Alpha 1 历史记录）'))
edit('docs/ai_harness/ROADMAP.md',lambda s:s.replace('[实际报告](ALPHA2.md)','[选录与边界](../TOOLCHAIN_STATUS.md)'))
edit('docs/ai_harness/WORKFLOW.md',lambda s:s.replace('Alpha 1','Alpha 2').replace('本机说明','能力矩阵'))
files['docs/.gdignore']=b''
files['CHANGELOG.md']='''# 2.0.0-alpha.2 · 相对 Alpha 1
- scan 增加 ZIP 可选内存读取、解码预算和 GIF 时长。测试覆盖坏包、成员不落地、多帧及放大预览，17 → 20 项。
- sprite-plan 小格整数最近邻，sprite-build 重载逐帧核验源图、region 与 filter_clip。引擎验证需重新导入、切分和生成。
- play-test 支持 key 和 --fixed-fps。回归移动、UI 点击和实际游戏键盘输入。已知定步截图会推进时间。
- V1.8 现场补充与 14 模板。集成入口、流程和路线已适配独立归档。五个工具文件来自本地 Alpha 2，未带入游戏业务。
'''.encode()
files['docs/TOOLCHAIN_STATUS.md']='''# Alpha 2 历史实测与复验入口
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
'''.encode()
ev='docs/evidence/'
files[ev+'unit.log']=(old/'unit.log').read_bytes()
runs=load(out/'audit.json')['runs']
cases={}
for path,r in runs.items():
    key=Path(path).name
    if key.startswith(('179784125229','179784152555')):
        files[ev+('atlas.json' if 'sprite' in key else 'scene.json')]=(Path(path)/'native.json').read_bytes()
    if 'play_test' in key:
        cases[key]=dict(r,fixed='--fixed-fps' in load(Path(path)/'result.json')['command'])
files[ev+'cases.json']=json.dumps(cases,indent=2).encode()
for k,v in files.items():
    check(not re.search(rb'(?i)FreeKnight|CodexGodot|[A-Z]:[\\/]+Users|PRIVATE KEY|v_yyll',v), k)
    check(not Path(k).is_absolute() and '..' not in Path(k).parts,k)
files['SHA256SUMS']=''.join(f'{sha256(v).hexdigest()}  {k}\n' for k,v in sorted(files.items())).encode()
with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for k,v in sorted(files.items()): z.writestr(k,v)
dest=out/'clean'
dest.mkdir()
with zipfile.ZipFile(bundle) as z:
    check(not z.testzip() and set(z.namelist())==set(files),'zip')
    z.extractall(dest)
    check(all((dest/k).read_bytes()==v for k,v in files.items()),'extract')
bundle.with_suffix('.zip.sha256').write_text(digest(bundle)+'  '+bundle.name+'\n')
print(digest(bundle),len(files))
