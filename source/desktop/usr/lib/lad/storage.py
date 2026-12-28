"""Local filesystem work for OPPC Files. No GTK calls from worker threads."""
from pathlib import Path
import os, stat, json, subprocess, shutil

def flatten(devices, transport=None, removable=False, model=None):
    for d in devices:
        if d.get("type") in ("loop","rom","zram"):continue
        bus=d.get("tran") or transport
        hot=removable or bool(d.get("rm")) or bus=="usb"
        product=d.get("model") or model
        path=d.get("mountpoint")
        if path and not path.startswith("/"):path=None
        if d.get("fstype") not in (None,"","swap","LVM2_member","linux_raid_member") and not d.get("name","").startswith("zram"):
            yield dict(d,mountpoint=path,hot=hot,bus=bus,model=product)
        yield from flatten(d.get("children") or (),bus,hot,product)

def volumes():
    result=[]
    try:
        data=subprocess.check_output(["lsblk","-Jb","-o","NAME,PATH,TYPE,FSTYPE,LABEL,SIZE,RO,RM,TRAN,MOUNTPOINT,FSSIZE,FSAVAIL,FSUSED,UUID,MODEL"],text=True,timeout=6)
        # lsblk repeats a shared RAID or LVM volume under each parent.
        by_device={}
        for d in flatten(json.loads(data)["blockdevices"]):
            by_device.setdefault(d.get("path") or d["name"],d)
        result=list(by_device.values())
    except (OSError,subprocess.SubprocessError,ValueError):
        pass
    if not any(d["mountpoint"]=="/" for d in result):
        usage=shutil.disk_usage("/")
        result.insert(0,dict(name="OPPC",mountpoint="/",fssize=usage.total,fsused=usage.used,fsavail=usage.free,hot=False))
    return sorted(result,key=lambda d:(d["mountpoint"]!="/",not d["hot"],d["name"]))

def may_unmount(path):
    if not path or ".." in Path(path).parts:return False
    return any(Path(base) in Path(path).parents for base in ("/media","/run/media","/mnt"))

def valid_name(name):
    return bool(name.strip()) and name not in (".","..") and "/" not in name and "\0" not in name

def _ordered(rows,folder,cancel):
    if cancel.is_set():return []
    # Every name has the same directory prefix. Fold only the basename.
    offset=len(os.path.join(os.fspath(folder),""))
    rows.sort(key=lambda x:(not x[1],x[0][offset:].casefold()))
    return [] if cancel.is_set() else rows

def _native_scan(folder,hidden,cancel):
    import ctypes as ct
    lib=ct.CDLL(str(Path(__file__).with_name("files-rs.so")))
    start,step,close=lib.oppc_dir_open_v1,lib.oppc_dir_next_v1,lib.oppc_dir_close_v1
    start.argtypes=[ct.c_char_p,ct.c_bool]
    start.restype=ct.c_void_p
    step.argtypes=[ct.c_void_p,ct.POINTER(ct.c_void_p),ct.POINTER(ct.c_size_t)]
    step.restype=ct.c_int
    close.argtypes=[ct.c_void_p]
    close.restype=None
    root=os.fspath(folder)
    if "\0" in root:raise ValueError("embedded null byte")
    handle=start(os.fsencode(root),hidden)
    if not handle:return None
    try:
        rows=[]
        data,size=ct.c_void_p(),ct.c_size_t()
        while not cancel.is_set():
            more=step(handle,ct.byref(data),ct.byref(size))
            if more<0:return None
            if cancel.is_set():return []
            if size.value:
                for record in ct.string_at(data,size.value).decode("utf8").split("\0")[:-1]:
                    kind,length,stamp,name=record.split(" ",3)
                    rows.append((os.path.join(root,name),kind=="1",int(length),int(stamp)))
            if not more:return _ordered(rows,root,cancel)
        return []
    finally:close(handle)

def scan(folder,hidden,cancel):
    if cancel.is_set():return []
    if os.getenv("OPPC_FILES_BACKEND")!="python" and os.name=="posix":
        try:rows=_native_scan(folder,hidden,cancel)
        except (OSError,AttributeError):rows=None
        if rows is not None:return rows
    return _python_scan(folder,hidden,cancel)

def _python_scan(folder,hidden,cancel):
    entries=[]
    with os.scandir(folder) as it:
        for item in it:
            if cancel.is_set():return []
            if not hidden and item.name.startswith("."):continue
            # GTK strings must be UTF-8. Do not map an invalid byte to another file.
            try:item.name.encode("utf-8")
            except UnicodeError:continue
            try:info=item.stat(follow_symlinks=False)
            except OSError:continue
            isdir=stat.S_ISDIR(info.st_mode)
            if stat.S_ISLNK(info.st_mode):
                try:isdir=item.is_dir()
                except OSError:pass  # A loop or unreadable target is still a visible link.
            entries.append((item.path,isdir,info.st_size,int(info.st_mtime)))
    return _ordered(entries,folder,cancel)

class History:
    def __init__(self,path):
        self.items=[path]
        self.index=0
    @property
    def path(self):return self.items[self.index]
    def visit(self,path):
        if path==self.path:return
        self.items=self.items[:self.index+1]+[path]
        self.items=self.items[-80:]
        self.index=len(self.items)-1
    def step(self,delta):
        if 0<=self.index+delta<len(self.items):self.index+=delta
        return self.path
