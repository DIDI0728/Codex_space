"""A3-SAFE-02. Preview one approved operation in a new local Windows project."""
import argparse
import json
from pathlib import Path
import secrets
import sys
import time

import harness as h
import background
from live import require
import safe_files as fs
from safe_process import Owned, environment, PROBE, verify_profile

ENGINE = '4.8.stable.official.6b1d9928d'


def check_reply(reply, request):
    for key,value in request.items():
        if key != 'op':
            require(type(reply.get(key)) is type(value) and reply[key] == value,'wrong reply '+key)
    require(reply['state']['root'] == request['scene'],'wrong root')
    require(reply.get('ok') is True, reply.get('error','invalid reply'))
    require(reply['op'] == request['op'],'wrong reply op')


class Preview:
    def __init__(self, source, folder, plan, approved, case):
        self.source = fs.checked(source)
        self.folder = fs.checked(folder)
        self.project = self.folder/'project'
        self.plan = plan
        self.edit = plan['edit']
        self.approved = approved
        self.proc = None
        self.ipc = None
        self.fault = ''
        self.result = dict(case=case,tool=h.VERSION,engine=None,project=source.name,
                           plan_hash=approved,transaction=plan['transaction'],processes=[],
                           cancelled=False,lock='held',excluded=sorted(fs.EXCLUDED),
                           machine_assertions='NOT RUN',capture='N/A',visual_review='NOT RUN',
                           stages=[],command=sys.argv[1:])

    def stage(self, name):
        self.result['state'] = name
        self.result['stages'].append(dict(state=name,time=h.stamp()))
        h.write_json(self.folder/'outcome.json',self.result)

    def start(self, log, args, **env):
        self.proc = Owned([self.binary,'--path',str(self.project),*args],self.project,
                          self.env|env,log,self.result['processes'])
        h.write_json(self.folder/'outcome.json',self.result)

    def finish(self, seconds):
        self.proc.wait(seconds)
        finished,self.proc = self.proc,None
        finished.verify()

    def checkpoint(self, name, request=None):
        """Overridden only by the dedicated integration fixture."""

    def request(self, op, timeout=12):
        if self.proc.process.poll() is not None:
            raise RuntimeError('editor disconnected')
        request = dict(self.identity,seq=self.seq,op=op)
        sent = request.copy()
        self.checkpoint('send',sent)
        path = self.ipc/str(self.seq)
        reply = path.with_suffix('.reply')
        require(not reply.exists() and not path.with_suffix('.request').exists(),'old reply or request')
        h.write_json(path.with_suffix('.request'),sent)
        self.seq += 1
        deadline = time.monotonic()+timeout
        while not reply.exists():
            if self.proc.process.poll() is not None:
                raise RuntimeError('editor disconnected')
            if time.monotonic() >= deadline:
                raise TimeoutError(op)
            time.sleep(.04)
        data = h.read_json(fs.checked(reply))
        check_reply(data,request)
        return data

    def editor(self, mode):
        self.result['desktop'] = background.verify()
        sid = self.plan['session'] if mode == 'preview' else secrets.token_hex(16)
        self.ipc = self.folder/mode
        self.ipc.mkdir()
        h.write_json(self.ipc/'plan.json',self.plan)
        fingerprint = h.hash_file(self.ipc/'plan.json')
        self.seq = 0
        self.start(self.ipc/'editor.log',['--editor',self.edit['scene']],
                   SAFE_SESSION=sid,SAFE_FOLDER=self.ipc.as_posix(),SAFE_MODE=mode,
                   SAFE_HASH=fingerprint,SAFE_FAULT=self.fault)
        self.identity = dict(schema=2,transaction=self.plan['transaction'],session=sid,
                             plan=fingerprint,scene=self.edit['scene'],pid=self.proc.process.pid)
        info = self.request('inspect',40)
        require(info['renderer'] != 'headless' and Path(info['profile']) == self.user_dir,
                'editor renderer or profile')
        state = info['state']
        require(not state['dirty'] and not state['playing'] and not state['busy'],'unstable editor')
        if mode == 'preview':
            require(state['hash'] == self.edit['before'],'initial scene')
            self.checkpoint('inspect')
            self.stage('EDITING')
            self.boundary()
            action = self.request('apply')
            require(action['undo'] and action['redo'] and action['owner'] == '.' and
                    action['text'] == self.edit['text'] and action['original'] ==
                    info['nodes'][self.edit['label']]['text'],'history')
            self.result['action'] = action
            self.checkpoint('edited')
            if self.proc.process.poll() is not None:
                raise RuntimeError('editor disconnected before save')
            self.boundary()
            self.stage('SAVING')
            saved = self.request('save',2 if self.fault in ('before_save','after_save') else 20)
            self.after = saved['state']['hash']
            require(saved['save_error'] == 0 and self.after != self.edit['before'] and
                    not saved['state']['dirty'],'save')
            self.verify_nodes(saved['snapshot'])
            self.result['saved'] = self.after
        else:
            require(state['hash'] == self.after,'reopen hash')
            self.verify_nodes(info)
            self.result['reopened'] = True
        self.request('close')
        self.finish(20)
        self.ipc = None

    def verify_nodes(self, snapshot):
        label = snapshot['nodes'][self.edit['label']]
        require(label['owner'] == '.' and label['text'] == self.edit['text'],'label binding')
        if 'instance' in self.edit:
            child = snapshot['nodes'][self.edit['parent']+'/'+self.edit['name']]
            require(child['source'] == self.edit['instance'] and child['owner'] == '.','instance binding')

    def boundary(self):
        require(fs.manifest(self.source) == self.before, 'source changed')
        require(fs.manifest(self.project) == self.before, 'work changed')
        fs.verify_plan(self.source,self.plan,self.before,self.approved)

    def execute(self):
        self.stage('PREFLIGHT')
        fs.verify_plan(self.source,self.plan,self.before,self.approved)
        self.binary = h.engine_path()
        require(self.binary and not self.binary.endswith('_console.exe'),'use direct Godot executable')
        self.result['engine'] = h.engine_version(self.binary,self.folder)
        require(self.result['engine'] == ENGINE, 'unsupported engine')
        fs.copy_project(self.source,self.project,self.before)
        h.write_json(self.folder/'work_manifest.json',fs.manifest(self.project))
        self.env = environment(self.folder)
        probe = self.folder/'probe.gd'
        probe.write_text(PROBE,encoding='utf8')
        token = secrets.token_hex(12)
        self.start(self.folder/'profile.log',['--headless','--script',str(probe)],SAFE_SENTINEL=token)
        self.finish(20)
        self.user_dir = verify_profile(self.folder,token)
        self.result['profile'] = str(self.user_dir)
        self.start(self.folder/'import.log',['--headless','--import'])
        self.finish(70)
        self.boundary()
        self.editor('preview')
        after_save = fs.manifest(self.project)
        delta = fs.changes(self.before,after_save)
        h.write_json(self.folder/'after_save.json',delta)
        require(fs.manifest(self.source) == self.before, 'source changed before reopen')
        target = self.plan['allowed'][0]
        require(after_save[target]['sha256'] == self.after, 'changed after save')
        require(all(key == target or key.endswith(('.tres','.uid','.import')) for key in delta),
                'unexpected files before reopen')
        self.result['intermediate_changes'] = sorted(delta)
        self.stage('REOPENING')
        self.editor('reopen')
        self.checkpoint('exited')

    def stop(self):
        if not self.proc:
            return True
        if self.ipc:
            (self.ipc/'cancel').touch()
            self.result['cancelled'] = True
        try:
            self.proc.wait(6)
        except TimeoutError:
            if self.ipc and (self.ipc/'preserve.json').exists():
                return False
            if self.ipc and not self.fault:
                return False
            self.proc.terminate()
            self.proc.wait(8)
        return True

    def run(self):
        lock = fs.claim(self.source,self.folder,self.plan['transaction'])
        outcome = 'FAILED'
        self.before = None
        stopped = False
        try:
            self.stage('CREATED')
            h.write_json(self.folder/'plan.json',self.plan)
            self.before = fs.manifest(self.source)
            h.write_json(self.folder/'source_manifest.json',self.before)
            self.execute()
            outcome = 'VERIFIED'
        except BaseException as exc:
            self.result['error'] = repr(exc)
            if isinstance(exc,TimeoutError):
                outcome = 'TIMEOUT'
            elif isinstance(exc,h.Failure):
                outcome = 'REJECTED'
        try:
            stopped = self.stop()
            if not stopped:
                outcome = 'INDETERMINATE'
            elif self.before is not None and self.project.exists():
                after = fs.manifest(self.project)
                h.write_json(self.folder/'work_final.json',after)
                delta = fs.audit_diff(self.source,self.project,self.before,after,self.folder)
                self.result['touched'] = delta
                if outcome == 'VERIFIED':
                    target = self.plan['allowed'][0]
                    require(self.result['intermediate_changes'] == [target] and
                            list(delta) == [target] and delta[target]['kind']=='modified'
                            and after[target]['sha256']==self.after, 'unapproved changes')
        except BaseException as exc:
            self.result['audit_error'] = repr(exc)
            outcome = 'REJECTED' if stopped else 'INDETERMINATE'
        try:
            final = fs.manifest(self.source)
            h.write_json(self.folder/'source_final.json',final)
            if self.before is not None:
                self.result['source_delta'] = fs.changes(self.before,final)
                if self.before != final and stopped:
                    outcome = 'SOURCE_CHANGED'
            if stopped:
                fs.release(lock,self.plan['transaction'])
                self.result['lock'] = 'released'
        except BaseException as exc:
            self.result['final_error'] = repr(exc)
            outcome = 'INDETERMINATE'
        self.result.update(machine_assertions='PASS' if outcome=='VERIFIED' else 'FAIL',
                           exit_code=0 if outcome=='VERIFIED' else 1)
        self.stage(outcome)
        return self.result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['plan','preview'])
    parser.add_argument('source',type=Path)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--approve')
    parser.add_argument('--case',default='manual')
    parser.add_argument('--trusted',required=True,action='store_true')
    args = parser.parse_args()
    if args.mode == 'preview':
        background.isolate()
    source = fs.checked(args.source)
    destination = fs.checked(args.output)
    require(not destination.is_relative_to(source),'output inside source')
    data = h.read_json(fs.checked(args.input))
    if args.mode == 'plan':
        plan = fs.build_plan(source,data,fs.manifest(source))
        with destination.open('x',encoding='utf8') as file:
            json.dump(plan,file,ensure_ascii=False,indent=2)
        print(fs.digest(plan))
        return 0
    run = Preview(source,destination,data,args.approve,args.case)
    result = run.run()
    print(result['state'],destination,result.get('error',''),result.get('audit_error',''))
    return result['exit_code']


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError,h.Failure) as exc:
        print('REJECTED',exc)
        sys.exit(1)
