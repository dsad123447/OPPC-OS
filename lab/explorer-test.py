import sys,tempfile,threading
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"source/desktop/usr/lib/lad"))
from storage import *
h=History("@pc")
h.visit("/a")
h.visit("/b")
assert h.step(-1)=="/a"
h.visit("/c")
assert h.step(1)=="/c"
for i in range(105):h.visit(str(i))
assert len(h.items)==80 and h.path=="104"
assert all(valid_name(n) for n in ["你好","Тест.txt","x space","-abc"])
assert not any(valid_name(n) for n in [" ",".","..","bad/name","\0"])
assert may_unmount("/media/OPPC/usb") and may_unmount("/run/media/demo/x")
assert not any(may_unmount(p) for p in [None,"","/","/boot","/home","/mnt/../boot","/mediax/x"])
media=list(flatten([{"name":"sda","tran":"usb","model":"External","children":[{"name":"sda1","fstype":"ntfs","mountpoint":"/media/USB"},{"name":"sda2","fstype":"exfat"},{"name":"sda3","fstype":"swap"}]},{"name":"mmcblk0p1","fstype":"ext4","mountpoint":"/"}]))
assert len(media)==3 and media[0]["hot"] and media[0]["model"]=="External"
assert media[1]["mountpoint"] is None and not media[-1]["hot"]
with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    (p/"folder").mkdir()
    for i in range(500):(p/str(i)).touch()
    (p/".secret").touch()
    cancel=threading.Event()
    assert len(scan(p,True,cancel))==502
    view=scan(p,False,cancel)
    assert len(view)==501 and view[0][1]
    cancel.set()
    assert not scan(p,True,cancel)
print("STORAGE_OK")
