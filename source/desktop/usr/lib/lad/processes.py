import os
from pathlib import Path
from desktop_tools import cpu_ticks,cpu_percent,memory,temperatures
from collections import deque
PAGE=os.sysconf("SC_PAGE_SIZE")
def process(folder):
    # The comm field can contain spaces and closing parentheses.
    text=(folder/"stat").read_text(errors="replace")
    prefix,tail=text.rsplit(")",1)
    fields=tail.split()
    return (prefix.split("(",1)[1],int(fields[19]),int(fields[11])+int(fields[12]),
            round(max(0,int(fields[21]))*PAGE/1048576,1),fields[0],folder.stat().st_uid)
class Samples:
    def __init__(self):
        self.previous={}
        self.cpu=None
        self.series=deque(maxlen=40)
    def collect(self):
        ticks=cpu_ticks()
        delta=ticks[0]-self.cpu[0] if self.cpu else 0
        usage=cpu_percent(self.cpu,ticks) if delta>0 else 0
        self.cpu=ticks
        mem=memory()
        ram=100*(1-mem["MemAvailable"]/mem["MemTotal"])
        self.series.append((usage,ram))
        now={}
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():continue
            try:name,start,proc,rss,state,uid=process(d)
            except (OSError,ValueError,IndexError):continue
            key=(int(d.name),start)
            before=self.previous.get(key,proc)
            pc=round(min(100,max(0,100*(proc-before)/delta)),1) if delta>0 else 0
            now[key]=proc
            yield key,(name,int(d.name),pc,rss,state,uid)
        self.previous=now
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
