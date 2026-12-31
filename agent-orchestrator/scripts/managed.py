import sqlite3,guard,contextlib,os,threading,subprocess,time
from provider_env import provider_env
from guard import Blocked,check,require

class ProcessTree:
    """Own only the local child tree. Attach before passing any task on stdin."""
    def __init__(self,proc):
        import ctypes as c
        from ctypes import wintypes as w
        self.proc=proc
        k=c.WinDLL('kernel32',use_last_error=True)
        k.CreateJobObjectW.argtypes=[c.c_void_p,w.LPCWSTR]
        k.CreateJobObjectW.restype=w.HANDLE
        k.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
        k.TerminateJobObject.argtypes=[w.HANDLE,w.UINT]
        k.CloseHandle.argtypes=[w.HANDLE]
        self.k=k
        self.handle=k.CreateJobObjectW(None,None)
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, BasicLimitInformation.LimitFlags
        flags=c.create_string_buffer(144 if c.sizeof(c.c_void_p)==8 else 112)
        c.c_uint32.from_buffer(flags,16).value=0x2000
        k.SetInformationJobObject.argtypes=[w.HANDLE,c.c_int,c.c_void_p,w.DWORD]
        if not self.handle or not k.SetInformationJobObject(self.handle,9,flags,c.sizeof(flags)) or not k.AssignProcessToJobObject(self.handle,int(proc._handle)):
            err=c.get_last_error()
            if self.handle: k.CloseHandle(self.handle)
            proc.kill()
            proc.wait()
            raise c.WinError(err)
    def kill(self):
        if not self.k.TerminateJobObject(self.handle,124) and self.proc.poll() is None:
            self.proc.kill()
    def empty(self,seconds=3):
        # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION.ActiveProcesses
        import ctypes as c
        from ctypes import wintypes as w
        query=self.k.QueryInformationJobObject
        query.argtypes=[w.HANDLE,c.c_int,c.c_void_p,w.DWORD,c.c_void_p]
        end=time.monotonic()+seconds
        info=c.create_string_buffer(48)
        while True:
            if not query(self.handle,1,info,48,None):return False
            if c.c_uint32.from_buffer(info,40).value==0:return True
            if time.monotonic()>=end:return False
            time.sleep(.05)

    def close(self):
        self.k.CloseHandle(self.handle)


def supervised_check(run,deadline):
    for attempt in range(3):
        require(not guard.stopped(),'emergency')
        require(time.monotonic()<deadline,'timeout')
        try:
            check(run)
            require(time.monotonic()<deadline,'timeout')
            return
        except sqlite3.OperationalError as exc:
            if attempt==2 or getattr(exc,'sqlite_errorcode',None) not in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):raise
            time.sleep(.05)

@contextlib.contextmanager
def managed(permit,cmd,timeout,**kw):
    permit.claim()
    if hasattr(permit,'announce'):permit.announce()
    # Do not pass controller identity or batch information to the provider.
    env=provider_env(permit.platform)
    proc=subprocess.Popen(cmd,creationflags=4,env=env,**kw)
    tree=None
    done=threading.Event()
    failure=[]
    deadline=time.monotonic()+timeout
    def watch():
        while not done.wait(.6):
            try:
                require(time.monotonic()<deadline,'timeout')
                supervised_check(permit.run,deadline)
            except Exception as exc:
                failure.append(str(exc) if isinstance(exc,Blocked) else 'guard_unavailable')
                tree.kill()
                return
    t=threading.Thread(target=watch,daemon=True)
    try:
        tree=ProcessTree(proc)
        permit.release(proc)
        t.start()
        yield proc
    finally:
        done.set()
        if t.ident:t.join()
        if tree:
            if proc.poll() is None:tree.kill()
            tree.close()
        elif proc.poll() is None:proc.kill()
        proc.wait()
        if failure:raise Blocked(failure[0])
