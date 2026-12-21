from pathlib import Path
import subprocess,os,sys,shutil,json,hashlib,difflib
base=Path('Safe02/risk').absolute()
base.mkdir()
p=base/'project'
shutil.copytree('Alpha3Demo',p,ignore=shutil.ignore_patterns('.godot','runs','__pycache__'))
shutil.copyfile('CodexGame/art/fox.tres',p/'art/fox.tres')
(p/'qa/marker.tscn').write_text('[gd_scene format=3]\n[node name="Marker" type="Node"]\n')
(p/'qa/risk.json').write_text(json.dumps(dict(scene='res://game/main.tscn',label='HUD/Title',parent='HUD',instance='res://qa/marker.tscn',name='Marker',text='Audit')))
env=os.environ.copy()
for k in ['APPDATA','LOCALAPPDATA']:
    d=base/k
    d.mkdir()
    env[k]=str(d)
def snapshot():
    return {x.relative_to(p).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in p.rglob('*') if x.is_file() and not set(x.parts)&{'.godot','runs'}}
before=snapshot()
for name,args in [('doctor',['harness.py','doctor']),('import',['harness.py','import']),('edit',['live.py','res://game/main.tscn','--isolated','--apply','qa/risk.json'])]:
    cmd=[sys.executable,'-B','tools/ai_godot/'+args[0],*args[1:]]
    r=subprocess.run(cmd,cwd=p,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
    (base/(name+'.log')).write_bytes(r.stdout)
    print(args,r.returncode,r.stdout[-230:])
    if r.returncode:break
after=snapshot()
print([k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)])
(base/'audit.json').write_text(json.dumps(dict(before=before,after=after),indent=2))
(base/'fox.diff').write_text(''.join(difflib.unified_diff(Path('CodexGame/art/fox.tres').read_text().splitlines(True),(p/'art/fox.tres').read_text().splitlines(True))))
