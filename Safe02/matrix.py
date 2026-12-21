"""Run from the workspace root. All mutations target disposable fixtures."""
from pathlib import Path
import sys,os,shutil,time,subprocess,json
sys.path.insert(0,str(Path('Alpha3Demo/tools/ai_godot').absolute()))
import harness as h
import safe_files as fs
from safe_edit import Preview
import background
background.isolate()

base=Path('Safe02',sys.argv[1]).absolute()
base.mkdir()
active=Path('Alpha3Demo').absolute()
fixture=base/'fixture'
fixture.mkdir()
(fixture/'project.godot').write_text('''; Engine configuration file.
; It's best edited using the editor UI and not directly,
; since the parameters that go here are not all obvious.
;
; Format:
;   [section] ; section goes between []
;   param=value ; assign values to parameters

config_version=5

[application]

config/name="HarnessTest"
run/main_scene="res://board.tscn"
config/features=PackedStringArray("4.8", "GL Compatibility")

[editor_plugins]

enabled=PackedStringArray("res://addons/ai_live/plugin.cfg")

[rendering]

renderer/rendering_method="gl_compatibility"
''',newline='\n')
(fixture/'board.tscn').write_text('''[gd_scene format=3]
[node name="Board" type="Node2D"]
[node name="UI" type="CanvasLayer" parent="."]
[node name="Status" type="Label" parent="UI"]
text = "Ready"
''')
(fixture/'tag.tscn').write_text('[gd_scene format=3]\n[node name="Tag" type="Node"]\n')
shutil.copytree(fs.PLUGIN,fixture/'addons/ai_live')
spec=dict(scene='res://board.tscn',label='UI/Status',original='Ready',text='Checked')
h.write_json(base/'fixture_manifest.json',fs.manifest(fixture))

class Inject(Preview):
    def checkpoint(self,name,request=None):
        fault=self.fault
        if name=='inspect':
            if fault in ('playing','dirty'):
                self.request('inject_play' if fault=='playing' else 'inject_dirty')
                time.sleep(1.8 if fault=='playing' else .2)
            if fault=='concurrent':
                args=[sys.executable,'-B',str(active/'tools/ai_godot/safe_edit.py'),'preview',
                      str(self.source),str(self.folder/'plan.json'),str(self.folder),'--trusted','--approve',self.approved]
                result=subprocess.run(args,capture_output=True,timeout=8)
                h.write_json(self.folder/'contender.json',dict(command=args[1:],rc=result.returncode,
                             message=result.stdout.decode()))
                assert result.returncode==1 and b'locked' in result.stdout
                (self.project/'board.tscn').write_text('; external fixture change\n')
            if fault=='stale_reply':
                h.write_json(self.ipc/'1.reply',h.read_json(self.ipc/'0.reply'))
            if fault=='tamper':
                with (self.ipc/'plan.json').open('a') as f:
                    f.write(' ')
        if name=='send' and request['op']=='apply':
            if fault in ('session','plan','transaction','scene'):
                request[fault]='invalid'
            if fault=='seq':
                request['seq']=33
            if fault=='duplicate':
                request.update(h.read_json(self.ipc/'0.request'))
        if name=='edited':
            if fault=='kill':
                self.proc.terminate()
                self.proc.process.wait(6)
            if fault=='external':
                (self.source/'user.txt').write_text('new external content')
        if name=='exited' and fault=='metadata':
            (self.project/'unapproved.uid').write_text('injected fixture metadata')

cases=['uid','dirty','playing','kill','before_save','after_save','concurrent','external','normal',
       'session','seq','duplicate','plan','tamper','stale_reply','metadata','stale','instance_stale','approval']
for case in sys.argv[2:] or cases:
    source=fixture
    operation=spec
    if case=='uid':
        source=base/'uid_source'
        fs.copy_project(active,source,fs.manifest(active))
        shutil.copyfile('CodexGame/art/fox.tres',source/'art/fox.tres')
        operation=dict(scene='res://game/main.tscn',label='HUD/Title',original='渡  火',text='UID audit')
    if case in ('normal','instance_stale'):
        operation=dict(scene='res://board.tscn',parent='UI',label='UI/Status',instance='res://tag.tscn',
                       name='Badge',text='Done')
    if case in ('stale','instance_stale','external'):
        source=base/(case+'_source')
        fs.copy_project(fixture,source,fs.manifest(fixture))
    plan=fs.build_plan(source,operation,fs.manifest(source))
    approved=fs.digest(plan)
    if case in ('stale','instance_stale'):
        with (source/('tag.tscn' if case=='instance_stale' else 'board.tscn')).open('a') as f:
            f.write('\n')
    if case=='approval':
        plan['allowed'].append('tag.tscn')
    test=Inject(source,base/case,plan,approved,case)
    test.fault=case
    result=test.run()
    print(case,result['state'],result.get('error'),result.get('audit_error'),list(result.get('touched',{})),flush=True)
