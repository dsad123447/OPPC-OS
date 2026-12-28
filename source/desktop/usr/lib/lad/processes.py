import os
from pathlib import Path
from desktop_tools import cpu_ticks,cpu_percent,memory,temperatures
from collections import deque
PAGE=os.sysconf("SC_PAGE_SIZE")
def process(folder):
    # The comm field can contain spaces and closing parentheses.
    with open(os.path.join(folder,"stat"),encoding="utf-8",errors="replace") as f:
        text=f.read()
    prefix,tail=text.rsplit(")",1)
    fields=tail.split()
    return (prefix.split("(",1)[1],int(fields[19]),int(fields[11])+int(fields[12]),
            round(max(0,int(fields[21]))*PAGE/1048576,1),fields[0],folder.stat().st_uid)
def _load_native():
    if os.getenv("OPPC_TASKS_BACKEND")=="python":return None
    import ctypes as ct
    try:
        lib=ct.CDLL("/usr/lib/lad/processes-rs.so")
        lib.oppc_snapshot_v1.argtypes=[]
        lib.oppc_snapshot_v1.restype=ct.c_void_p
        lib.oppc_free_v1.argtypes=[ct.c_void_p]
        lib.oppc_free_v1.restype=None
        return lib
    except (OSError,AttributeError):return None
_native=_load_native()
def system_sample():
    if _native and hasattr(_native,"oppc_system_v1"):
        import ctypes as ct
        fn=_native.oppc_system_v1
        fn.argtypes=[ct.POINTER(ct.c_int64),ct.c_size_t]
        fn.restype=ct.c_bool
        data=(ct.c_int64*7)()
        if fn(data,len(data)):
            mem=dict(zip(("MemTotal","MemAvailable","SwapTotal","SwapFree"),data[2:6]))
            temp=None if data[6]==-(1<<63) else data[6]/1000
            return (data[0],data[1]),mem,temp
    temp=next(temperatures(),None)
    return cpu_ticks(),memory(),temp[1] if temp else None
def snapshot():
    if _native:
        import ctypes as ct
        ptr=_native.oppc_snapshot_v1()
        if ptr:
            try:lines=ct.string_at(ptr).decode("ascii").splitlines()
            finally:_native.oppc_free_v1(ptr)
            if lines:
                for line in lines:
                    pid,start,ticks,pages,state,uid,name=line.split(" ",6)
                    yield (int(pid),bytes.fromhex(name).decode(errors="replace"),int(start),
                           int(ticks),round(int(pages)*PAGE/1048576,1),state,int(uid))
                return
    with os.scandir("/proc") as dirs:
        for d in dirs:
            if not d.name.isdigit():continue
            try:yield (int(d.name),*process(d))
            except (OSError,ValueError,IndexError):continue

class Samples:
    def __init__(self):
        self.previous={}
        self.cpu=None
        self.series=deque(maxlen=40)
    def collect(self):
        ticks,mem,temperature=system_sample()
        delta=ticks[0]-self.cpu[0] if self.cpu else 0
        usage=cpu_percent(self.cpu,ticks) if delta>0 else 0
        ram=100*(1-mem["MemAvailable"]/mem["MemTotal"])
        now={}
        for pid,name,start,proc,rss,state,uid in snapshot():
            key=(pid,start)
            before=self.previous.get(key,proc)
            pc=round(min(100,max(0,100*(proc-before)/delta)),1) if delta>0 else 0
            now[key]=proc
            yield key,(name,pid,pc,rss,state,uid)
        # A caller may stop iteration early. Advance both CPU baselines together.
        self.cpu=ticks
        self.previous=now
        self.series.append((usage,ram))
        self.temperature=temperature
        self.mem=mem
def close_process(key):
    import signal
    pid,start=key
    if not hasattr(os,"pidfd_open"):raise OSError("pidfd unavailable")
    fd=os.pidfd_open(pid)
    try:
        name,stamp,_,_,_,uid=process(Path("/proc")/str(pid))
        if stamp!=start or uid!=os.getuid() or pid in (os.getpid(),os.getppid(),1) or name in (
            "systemd","dbus-daemon","openbox","lad-session","pcmanfm","tint2","Xorg","lxpolkit","oppc-welcome"):
            raise PermissionError("Защищённый или уже завершённый процесс / Protected or expired process")
        signal.pidfd_send_signal(fd,signal.SIGTERM)
    finally:os.close(fd)
