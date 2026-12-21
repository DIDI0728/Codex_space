"""Local Alpha 2 evidence cross-check. Run in CodexGame, with sibling work directories intact."""
from pathlib import Path
from hashlib import sha256
import json,zipfile,csv
root=Path('.ai_godot/runs')
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
def digest(p):return sha256(Path(p).read_bytes()).hexdigest()
original=load('docs/assets/asset_catalog.json')['assets']
assert len(original)==len(set(a['asset_id'] for a in original))==242
with zipfile.ZipFile('Resource/FreeKnight_v1.zip') as z:
    assert len([p for p in z.infolist() if not p.is_dir()])==242
    for a in original:
        assert sha256(z.read(a['path'].split('!/')[-1])).hexdigest()==a['sha256']
        assert a['decode_status']=='PASS' and a['semantic_status']=='VISUALLY_REVIEWED' and not a['runtime']
matches=0
for a in original[:240]:
    if a['format']=='PNG':
        b,=[b for b in original[:240] if b['format']=='GIF' and (b['style'],b['suggested_role'])==(a['style'],a['suggested_role'])]
        assert b['bounds']==a['bounds'] and len(a['order'])==b['frames']
        matches+=1
assert matches==120
art=load(root/'1797841203395666000_assets/asset_catalog.json')['assets']
assert len(art)==9
gamefiles=[*Path('game').glob('*.tscn'),*Path('game').glob('*.gd'),Path('project.godot'),Path('art/fox.tres')]
text=''.join(p.read_text(encoding='utf8') for p in gamefiles)
assert 'res://Resource/' not in text and 'FreeKnight' not in text
for a in art:
    assert a['path'] in text and digest(a['path'][6:])==a['sha256']
    a.update(semantic_status='VISUALLY_REVIEWED',asset_id='ember_'+Path(a['path']).stem,confidence='high',suggested_role={'fox':'纸狐右向动作，左向由 flip_h 镜像','gate':'出口鸟居','spark':'可拾取火种与 HUD 图标','glow':'门开启光晕','valley':'黄昏山谷与湖面'}.get(Path(a['path']).stem,'平台，承重面位于图内 y=10'))
plan=load('qa/fox_plan.json')
metrics=load(root/'1797841220792141700_sprite_plan/frame_metrics.json')
assert all(not m['fully_transparent'] for m in metrics) and len(metrics)==24
assert digest('art/fox.png')==plan['source_sha256']
assert [n for a in plan['animations'] for n in a['frames']]==list(range(24))
assert sum(a['regions_verified'] for a in load(root/'1797841252297733500_sprite_build/native.json')['animations'])==24
write('docs/assets/runtime.json',dict(assets=art,source='qa/fox_plan.json',cells=metrics))
cases=[]
for name,id in zip(['route','edge','locked','keyboard','keyboard'],['1797841488314554500','1797841492679910200','1797841496335890200','1797841502124369000','1797841527201348700']):
    d=root/(id+'_play_test')
    report=load(d/'result.json')
    request=load(d/'request.json')
    spec=load('qa/'+name+'.json')
    assert report['status']=='PASS' and not report['error_markers'] and report['exit_code']==0
    assert spec['steps']==request['steps'] and spec['scene']==request['scene']
    steps=report['native_report']['steps']
    assert len(steps)==len(spec['steps']) and all(s['status']=='PASS' for s in steps)
    shots={p.name:digest(p) for p in d.glob('*.png')}
    assert set(shots)=={s['name']+'.png' for s in spec['steps'] if s['type']=='screenshot'}
    cases.append(dict(case=name,run=d.as_posix(),fixed='--fixed-fps' in report['command'],checks=report['native_report']['assertions_executed'],screens=shots,review='AI viewed all listed PNGs'))
write('docs/ai_harness/evidence.json',dict(cases=cases,game={str(p):digest(p) for p in gamefiles}))
print('120 animation pairs, 242 hashes, 9 runtime assets, 24 cells validated')
print('fixed scenarios',sum(c['checks'] for c in cases[:4]),'assertions, normal speed',cases[-1]['checks'],'assertions')
print('screens',sum(len(c['screens']) for c in cases))
for row in csv.DictReader(Path('../Alpha2Evidence/baseline.csv').open(encoding='utf-8-sig')):
    p=Path(row['Path']).relative_to(Path.cwd())
    if row['Hash'].lower()!=digest(p):
        assert digest(Path('../Alpha2Evidence')/p)==row['Hash'].lower()
        print('modified with original retained',p)
    if p.suffix=='.zip':assert row['Hash'].lower()==digest(p)
