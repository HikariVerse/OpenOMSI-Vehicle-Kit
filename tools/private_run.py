"""Windows window-mode tests only. Based on R06/source/desk.py.
A private, non-interactive desktop prevents synthetic input from changing the user's focus.
The simulator reads its own OMSI_INPUT. No desktop switch or global input.
"""
import msvcrt
import os
import subprocess
import time
import win32con
import win32event
import win32process
import win32service


def run(cmd, env, folder, out, err, timeout):
    desktop=f'VehicleKit_{os.getpid()}_{time.monotonic_ns()}'
    desk=win32service.CreateDesktop(desktop,0,win32con.GENERIC_ALL,None)
    handle=None
    try:
        si=win32process.STARTUPINFO()
        si.lpDesktop=desktop
        si.dwFlags=win32con.STARTF_USESTDHANDLES
        with open(os.devnull,'rb') as dev:
            handles=[msvcrt.get_osfhandle(f.fileno()) for f in (dev,out,err)]
            try:
                for h in handles:
                    os.set_handle_inheritable(h,True)
                si.hStdInput,si.hStdOutput,si.hStdError=handles
                handle,thread,_,_=win32process.CreateProcess(str(cmd[0]),subprocess.list2cmdline(cmd),None,None,
                    True,0x400|subprocess.CREATE_NO_WINDOW,env,str(folder),si)
                thread.Close()
            finally:
                for h in handles:
                    os.set_handle_inheritable(h,False)
            if win32event.WaitForSingleObject(handle,int(timeout*1000))!=win32event.WAIT_OBJECT_0:
                raise subprocess.TimeoutExpired(cmd,timeout)
            return win32process.GetExitCodeProcess(handle)
    finally:
        if handle is not None:
            if win32event.WaitForSingleObject(handle,0)!=win32event.WAIT_OBJECT_0:
                win32process.TerminateProcess(handle,101)
                win32event.WaitForSingleObject(handle,5000)
            handle.Close()
        desk.CloseDesktop()
