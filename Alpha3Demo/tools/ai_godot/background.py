"""Launch this Python entry point on a private, non-input Windows desktop."""
import ctypes as c
from ctypes import wintypes as w
import os
import msvcrt
import tempfile
from pathlib import Path
import secrets
import subprocess
import sys

user = c.WinDLL('user32', use_last_error=True)
kernel = c.WinDLL('kernel32', use_last_error=True)
for function in (user.CreateDesktopW,user.GetThreadDesktop,user.OpenInputDesktop):
    function.restype = w.HANDLE


class Startup(c.Structure):
    _fields_ = [('cb',w.DWORD),('reserved',w.LPWSTR),('desktop',w.LPWSTR),
                ('title',w.LPWSTR),('sizes',w.DWORD*8),('show',w.WORD),
                ('length',w.WORD),('extra',c.c_void_p),('io',w.HANDLE*3)]


class Process(c.Structure):
    _fields_ = [('process',w.HANDLE),('thread',w.HANDLE),('pid',w.DWORD),('tid',w.DWORD)]


def name(handle):
    if not handle:
        raise c.WinError()
    buf = c.create_unicode_buffer(256)
    if not user.GetUserObjectInformationW(w.HANDLE(handle),2,buf,c.sizeof(buf),None):
        raise c.WinError()
    return buf.value


def verify():
    current = name(user.GetThreadDesktop(kernel.GetCurrentThreadId()))
    monitor = user.OpenInputDesktop(0,False,1)
    try:
        if (not current.startswith('GodotPreview_') or current == name(monitor)
                or current != os.environ.get('SAFE_DESKTOP')):
            raise RuntimeError('No isolated desktop. GUI launch blocked.')
    finally:
        if monitor:
            user.CloseDesktop(w.HANDLE(monitor))
    return current


def isolate():
    if 'SAFE_DESKTOP' in os.environ:
        verify()
        return
    desktop = 'GodotPreview_'+secrets.token_hex(12)
    handle = user.CreateDesktopW(desktop,None,None,0,0x01ff,None)
    if not handle:
        raise c.WinError()
    try:
        start = Startup()
        start.cb = c.sizeof(start)
        start.desktop = desktop
        proc = Process()
        command = subprocess.list2cmdline([sys.executable,'-B',str(Path(sys.argv[0]).absolute()),*sys.argv[1:]])
        variables = dict(os.environ,SAFE_DESKTOP=desktop)
        block = c.create_unicode_buffer('\0'.join(f'{k}={v}' for k,v in sorted(variables.items()))+'\0')
        with tempfile.TemporaryFile() as output, open(os.devnull,'rb') as stdin:
            read_handle = msvcrt.get_osfhandle(stdin.fileno())
            write_handle = msvcrt.get_osfhandle(output.fileno())
            for handle_id in (read_handle,write_handle):
                os.set_handle_inheritable(handle_id,True)
            start.sizes[7] = 0x100  # STARTF_USESTDHANDLES
            start.io[:] = [read_handle,write_handle,write_handle]
            if not kernel.CreateProcessW(sys.executable,c.create_unicode_buffer(command),None,None,
                                         True,0x08000400,block,None,c.byref(start),c.byref(proc)):
                raise c.WinError()
            kernel.CloseHandle(w.HANDLE(proc.thread))
            child = w.HANDLE(proc.process)
            try:
                if kernel.WaitForSingleObject(child,0xffffffff) != 0:
                    raise c.WinError()
                code = w.DWORD()
                if not kernel.GetExitCodeProcess(child,c.byref(code)):
                    raise c.WinError()
                output.seek(0)
                sys.stdout.buffer.write(output.read())
                raise SystemExit(code.value)
            finally:
                kernel.CloseHandle(child)
    finally:
        user.CloseDesktop(w.HANDLE(handle))
