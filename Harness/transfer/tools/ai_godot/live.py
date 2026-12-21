"""Run a dedicated local Godot editor. Only trusted, isolated projects."""
import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from pathlib import Path
import harness as h

def require(condition, reason):
    if not condition:
        raise h.Failure(reason)

def scene_file(root, path):
    require(isinstance(path,str) and re.fullmatch(r'res://(?:[\w-]+/)*[\w-]+\.tscn',path),'scene path')
    p=h.within(root,path)
    require(p.is_file() and h.res(root,p)==path,'missing or redirected scene')
    return p

def validate(root, spec):
    require(isinstance(spec,dict) and set(spec)=={'scene','parent','label','instance','name','text'},'schema')
    for k in ('parent','label','name','text'):
        require(isinstance(spec[k],str) and 0<len(spec[k])<=256,k)
    for part in [spec['name'],*spec['parent'].split('/'),*spec['label'].split('/')]:
        require(re.fullmatch(r'[A-Za-z_]\w*',part),'node path')
    target=scene_file(root,spec['scene'])
    source=scene_file(root,spec['instance'])
    require(target!=source,'self instance')
    return dict(spec,before=h.hash_file(target),source=h.hash_file(source))

def receive(path, seq, process, timeout):
    deadline=time.monotonic()+timeout
    while not path.exists():
        if process.poll() is not None:
            raise h.Failure('editor disconnected')
        if time.monotonic()>=deadline:
            raise h.Failure('editor timeout')
        time.sleep(.05)
    r=h.read_json(path)
    require(r.get('seq')==seq and isinstance(r.get('ok'),bool),'bad response')
    return r

def session(root, binary, scene, plan=None):
    sid=secrets.token_hex(16)
    folder=h.within(root,h.outdir(root)/'runs'/('live_'+sid))
    folder.mkdir(parents=True)
    env=dict(os.environ,AI_LIVE_SESSION=sid,AI_LIVE_PLAN='')
    if plan:
        shutil.copyfile(scene_file(root,scene),folder/'before.tscn')
        h.write_json(folder/'plan.json',plan)
        env['AI_LIVE_PLAN']=h.hash_file(folder/'plan.json')
    cmd=[binary,'--path',str(root),'--editor',scene]
    seq=0
    audit=[]
    def request(op):
        nonlocal seq
        tmp=folder/f'{seq}.part'
        tmp.write_text(op,encoding='ascii')
        tmp.rename(folder/f'{seq}.request')
        index=seq
        seq+=1
        try:
            r=receive(folder/f'{index}.reply',index,proc,35 if not index else 12)
        except (h.Failure, OSError, ValueError):
            (folder/'cancel').touch()
            audit.append(dict(op=op,seq=index,ok=False,time=h.stamp(),error='transport'))
            raise
        audit.append(dict(op=op,seq=index,ok=r['ok'],time=h.stamp(),pid=r['pid']))
        require(r['scene']==scene and r['pid']==audit[0]['pid'],'wrong editor')
        return r
    print('Evidence:',folder,flush=True)
    log=folder/'engine.log'
    with log.open('wb') as f:
        proc=subprocess.Popen(cmd,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:
            info=request('inspect')
            require(info['ok'] and info['protocol']==1 and info['renderer']!='headless','handshake')
            require(request('unsupported').get('error')=='unsupported','operation guard')
            if plan:
                require(not info['dirty'] and info['hash']==plan['before'],'dirty or stale')
                result=request('apply')
                require(result['ok'] and result['undo'] and result['redo'] and not result['dirty'],str(result))
                require(result['after']!=plan['before'] and result['after']==h.hash_file(scene_file(root,scene)),'save')
                info=request('inspect')
            else:
                require(request('apply').get('error')=='write_disabled','read-only guard')
        finally:
            try:
                if proc.poll() is None:
                    reply=request('close')
                    require(reply['ok'],'editor left open with pending changes')
                    proc.wait(timeout=20)
            finally:
                h.write_json(folder/'audit.json',dict(operations=audit,command=cmd,exit_code=proc.poll()))
    require(proc.returncode==0 and not h.ERROR_RE.search(log.read_text('utf8',errors='replace')),'editor log or exit')
    return info

def main():
    p=argparse.ArgumentParser()
    p.add_argument('scene')
    p.add_argument('--apply',help='reviewed patch JSON for disposable project only')
    p.add_argument('--isolated',required=True,action='store_true')
    args=p.parse_args()
    root=h.resolve_project('.')
    binary=h.engine_path()
    require(binary and h.engine_version(binary,root).startswith('4.8.'),'requires Godot 4.8')
    scene_file(root,args.scene)
    require('res://addons/ai_live/plugin.cfg' in (root/'project.godot').read_text('utf8')
            and (root/'addons/ai_live/live.gd').is_file(),'enable the reviewed ai_live plugin in the isolated project first')
    plan=None
    if args.apply:
        plan=validate(root,h.read_json(h.within(root,args.apply)))
        require(plan['scene']==args.scene,'different scene')
    info=session(root,binary,args.scene,plan)
    if plan:
        reopened=session(root,binary,args.scene)
        key=plan['parent']+'/'+plan['name']
        for snapshot in (info,reopened):
            child=snapshot['nodes'][key]
            require(child['owner']=='.' and child['source']==plan['instance'],'instance binding')
            require(snapshot['nodes'][plan['label']]['text']==plan['text'],'label')
        require(info['hash']==reopened['hash'] and info['pid']!=reopened['pid'],'reopen')
    print('PASS',info['project'],info['version'],len(info['nodes']),'nodes')

if __name__=='__main__':
    try:
        main()
    except (h.Failure, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        h.emit({'status':'FAIL','reason':str(exc)})
        raise SystemExit(1)
