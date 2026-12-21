"""T3 run only on a verified, fresh work copy. No source writes."""
from pathlib import Path
import json,sys,subprocess,os
sys.path.insert(0,'Alpha3Demo/tools/ai_godot')
import safe_files as fs
import harness as h
from safe_process import environment
import background
background.isolate()
base=fs.checked(Path('Safe02')/sys.argv[1])
p=base/'project'
result=h.read_json(base/'outcome.json')
assert result['state']=='VERIFIED' and result['lock']=='released'
assert fs.manifest(p)==h.read_json(base/'work_final.json')
dest=base/'game'
dest.mkdir()
h.write_json(dest/'desktop.json',dict(desktop=background.verify(),active=False))
env=environment(dest)
records=[]
def call(name,args):
    cmd=[sys.executable,'-B',*args]
    done=subprocess.run(cmd,cwd=p,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=160)
    (dest/(name+'.log')).write_bytes(done.stdout)
    records.append(dict(name=name,command=args,exit=done.returncode,time=h.stamp()))
    h.write_json(dest/'runs.json',records)
    print(name,done.returncode,done.stdout[-180:] if done.returncode else '',flush=True)
    return done.returncode
cli='tools/ai_godot/harness.py'
call('doctor',[cli,'doctor'])
call('check',[cli,'check','game/pause.tscn','game/pause.gd','game/main.tscn','project.godot'])
call('inspect',[cli,'inspect','game/pause.tscn'])
call('smoke',[cli,'smoke','--frames','120','--test-data-safe'])
for case,size,fixed in [('safe_pause','960x540',True),('safe_pause','1440x810',True),
                        ('safe_pause','960x720',True),('route','1440x810',True),('keyboard','960x540',False)]:
    name=case+'_'+size
    result=call(name,[cli,'play-test','qa/'+case+'.json','--graphical','--resolution',size,
                      '--test-data-safe']+(['--fixed-fps'] if fixed else []))
    run=sorted((p/'.ai_godot/runs').glob('*_play_test'))[-1]
    records[-1]['run']=run.name
    h.write_json(dest/'runs.json',records)
    if case=='safe_pause' and not result:
        call('frames_'+size,['qa/check_pause.py',str(run.relative_to(p)),size,'--scenario','safe_pause.json'])
last=fs.changes(h.read_json(base/'work_final.json'),fs.manifest(p))
h.write_json(dest/'after_tests.json',last)
if last or any(row['exit'] for row in records):
    raise SystemExit(1)
