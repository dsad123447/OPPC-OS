"""Run in the unpacked test root with Xvfb and a host build of processes.rs."""
import os,sys,runpy,ctypes,subprocess as sp
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root/'usr/lib/lad'))
import processes as p
if 'OPPC_TEST_LIB' in os.environ:
    lib=ctypes.CDLL(os.environ['OPPC_TEST_LIB'])
    lib.oppc_snapshot_v1.restype=ctypes.c_void_p
    lib.oppc_free_v1.argtypes=[ctypes.c_void_p]
    p._native=lib
assert p._native is not None
sample=p.Samples()
pid=os.getpid()
proc=sp.Popen(['sleep','60'])
try:
    import time
    for _ in range(150):
        if p.process(Path("/proc")/str(proc.pid))[4]=="S":break
        time.sleep(.02)
    expected=p.process(Path('/proc')/str(proc.pid))
    rust={row[0]:row[1:] for row in p.snapshot()}
    assert rust[proc.pid]==expected,(rust[proc.pid],expected)
    assert any(k[0]==pid for k,v in sample.collect())
finally:
    proc.terminate()
    proc.wait()
assert not any(k[0]==proc.pid for k,v in sample.collect())
p._native=None
assert pid in {x[0] for x in p.snapshot()}
print("Rust and Python agree, process exit and fallback OK",flush=True)
compat=runpy.run_path("usr/bin/oppc-compat")["target"]
assert compat(root/'usr/lib/lad/processes-rs.so')=='armhf'
assert compat(Path('/bin/ls'))=='amd64'
assert compat(Path('/tmp/oppc28.deb'))=='armhf'
print("ELF and DEB architecture OK",flush=True)
import gi
gi.require_version("Gdk","3.0")
from gi.repository import Gdk
gpio=runpy.run_path("usr/bin/oppc-gpio",run_name="test_gpio")
Gtk=gpio["Gtk"]
win=gpio["Panel"]()
win.show_all()
sel=win.view.get_selection()
sel.select_path(7)
assert not win.buttons[1].get_sensitive()
sel.select_path(2)
win.buttons[2].clicked()
assert win.demo==1 and not win.view.get_sensitive()
win.buttons[1].clicked()
assert win.demo==0
win.buttons[3].clicked()
assert win.req is None and win.view.get_sensitive()
sel.select_path(3)
win.buttons[0].clicked()
assert win.msg.get_text().endswith("0")
while Gtk.events_pending():Gtk.main_iteration()
w=win.get_window()
print("GPIO demo OK",w.get_width(),w.get_height(),flush=True)
Gdk.pixbuf_get_from_window(w,0,0,w.get_width(),w.get_height()).savev("/tmp/gpio28.png","png",[],[])
win.destroy()
