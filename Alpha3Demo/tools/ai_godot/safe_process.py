"""Windows process ownership and isolated user data for dedicated Godot sessions."""
from ctypes import WinDLL, byref, c_void_p, c_uint32, c_int64, Structure, WinError
from pathlib import Path
import os
import subprocess
import time

import harness as h
from live import require
from safe_files import checked

kernel = WinDLL('kernel32', use_last_error=True)
kernel.CreateJobObjectW.restype = c_void_p


class Accounting(Structure):
    _fields_ = [('times',c_int64*4), ('faults',c_uint32), ('total',c_uint32),
                ('active',c_uint32), ('terminated',c_uint32)]


class Owned:
    def __init__(self, cmd, cwd, env, log, records):
        self.log = log
        self.record = dict(command=cmd, start=h.stamp(), log=log.name, owned=False)
        records.append(self.record)
        self.job = c_void_p(kernel.CreateJobObjectW(None,None))
        if not self.job.value:
            raise WinError()
        with log.open('xb') as stream:
            self.process = subprocess.Popen(cmd,cwd=cwd,env=env,stdout=stream,
                                            stderr=subprocess.STDOUT)
        self.record['pid'] = self.process.pid
        if not kernel.AssignProcessToJobObject(self.job,c_void_p(int(self.process._handle))):
            self.process.terminate()
            self.record['exit'] = self.process.wait(6)
            raise WinError()
        self.record['owned'] = True

    def active(self):
        info = Accounting()
        import ctypes
        if not kernel.QueryInformationJobObject(self.job,1,byref(info),ctypes.sizeof(info),None):
            raise WinError()
        self.record.update(active=info.active,total=info.total,exit=self.process.poll())
        return info.active

    def wait(self, seconds):
        deadline = time.monotonic()+seconds
        while self.active():
            if time.monotonic() > deadline:
                raise TimeoutError('job still active')
            time.sleep(.05)
        self.record.update(exit=self.process.wait(2),end=h.stamp())
        kernel.CloseHandle(self.job)
        self.job = None

    def terminate(self):
        require(self.job and self.record['owned'], 'unknown process')
        self.record['terminate'] = h.stamp()
        if not kernel.TerminateJobObject(self.job, 91):
            raise WinError()

    def verify(self):
        require(self.record['exit'] == 0 and not h.ERROR_RE.search(
            self.log.read_text('utf8',errors='replace')), 'engine log or exit '+self.log.name)


def environment(folder):
    env = os.environ.copy()
    for key in list(env):
        if key.startswith(('AI_LIVE_', 'SAFE_')) and key != 'SAFE_DESKTOP':
            del env[key]
    for key in ('APPDATA','LOCALAPPDATA'):
        root = checked(folder/'profile'/key)
        root.mkdir(parents=True,exist_ok=True)
        env[key] = str(root)
    env['SAFE_PROFILE'] = Path(env['APPDATA']).as_posix()+'/'
    return env


PROBE = r'''extends SceneTree
func _initialize():
	var path := ProjectSettings.globalize_path("user://").simplify_path()
	var expected := OS.get_environment("SAFE_PROFILE")
	var token := OS.get_environment("SAFE_SENTINEL")
	print("USER_DIR=",path)
	if expected.is_empty() or not path.begins_with(expected) or token.is_empty():
		quit(2)
		return
	var name := "user://probe_" + token
	if FileAccess.file_exists(name):
		quit(3)
		return
	var file := FileAccess.open(name, FileAccess.WRITE)
	if not file:
		quit(4)
		return
	file.store_string(token)
	file.close()
	if FileAccess.get_file_as_string(name) != token:
		quit(5)
		return
	print("SENTINEL_OK=",token)
	quit()
'''


def verify_profile(folder, token):
    output = (folder/'profile.log').read_text('utf8')
    line = next(x for x in output.splitlines() if x.startswith('USER_DIR='))
    path = checked(line.split('=',1)[1])
    require(path.is_relative_to(folder/'profile/APPDATA') and 'SENTINEL_OK='+token in output,
            'profile escape')
    require(checked(path/('probe_'+token)).read_text() == token,'profile sentinel')
    return path
