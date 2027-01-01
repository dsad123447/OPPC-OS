#!/usr/bin/python3
"""Exercise the real window controllers, including cleanup in a shared GTK process."""
import gc
import os
import runpy
import sys
import time
import weakref
from pathlib import Path
assert Path.home().parent == Path("/tmp") and os.environ.get("OPPC_XVFB_BENCH") == "1"
sys.path.insert(0,"/usr/lib/lad")
mod=runpy.run_path("/usr/lib/lad/widgets",run_name="session_test")
Gtk,GLib,Gdk=mod["Gtk"],mod["GLib"],mod["Gdk"]
app=mod["Widgets"]()
assert app.register() and not app.get_is_remote()
os.environ["OPPC_WIDGETS_DESKTOP"]="1"
app.activate()
ctx=GLib.MainContext.default()
def spin(seconds=.25):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if not ctx.iteration(False):time.sleep(.01)
    Gdk.Display.get_default().sync()
def pss():
    return next(int(s.split()[1]) for s in Path("/proc/self/smaps_rollup").read_text().splitlines() if s.startswith("Pss:"))
def capture(name):
    if not os.getenv("SNAP"):return
    spin(.6)
    root=Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(root,0,0,root.get_width(),root.get_height()).savev(name+".png","png",[],[])
spin()
initial=len(app.windows)
assert initial and len(app.get_windows())==initial
app.open_window("Start")
spin()
assert app.menu.window.get_visible()
capture("menu")
app.open_window("Start")
assert not app.menu.window.get_visible()
app.open_window("Settings")
spin()
capture("settings")
win=next(w for w in app.get_windows() if w.get_name()=="oppc")
tabs=win.get_child()
assert tabs.get_n_pages()==7
def built(i):
    return bool(tabs.get_nth_page(i).get_child().get_child().get_children())
assert [i for i in range(7) if built(i)]==[0]
for index in (5,1,6,3,4,2,1,0):
    tabs.set_current_page(index)
    spin(.1)
    assert tabs.get_current_page()==index and built(index)
assert all(map(built,range(7)))
print("LAZY_TABS_OK",flush=True)
win.destroy()
del win,tabs
spin()
def close_files():
    app.open_window("Files")
    f=next(w for w in app.get_windows() if w.get_name()=="oppc")
    assert not f.standalone and f.get_visible()
    ref=weakref.ref(f)
    f.destroy()
    assert f.dead and not f.device_timer and not f.disk_timer and not f.refresh_timer
    return ref
refs=[]
for n in range(6):
    refs.append(close_files())
    spin(.25)
    gc.collect()
    print("CLOSED",n,"PSS_KiB",pss(),flush=True)
app.open_window("Files")
first=next(w for w in app.get_windows() if w.get_name()=="oppc")
spin(1)
first.go(str(Path.home()))
spin(1)
capture("files")
app.open_window("Files")
second=next(w for w in app.get_windows() if w.get_name()=="oppc" and w is not first)
assert second.path=="@pc" and first.path!=second.path
first.destroy()
assert second.get_visible()
second.destroy()
del first,second
spin(2)
gc.collect()
print("RETAINED",sum(ref() is not None for ref in refs),flush=True)
assert not any(ref() is not None for ref in refs)
if app.menu.window:
    app.menu.window.destroy()
assert len(app.get_windows())==initial
app.activate()
assert app.controls
app.controls.destroy()
# A widget click must open a folder in this session without spawning another GTK process.
def buttons(root):
    if isinstance(root,Gtk.Button):yield root
    elif isinstance(root,Gtk.Container):
        for child in root.get_children():yield from buttons(child)
if "folders" not in app.windows:
    app.update("cards",["folders"])
folder=next(b for b in buttons(app.windows["folders"]) if b.get_tooltip_text() and b.get_tooltip_text().endswith(" · "+str(Path.home())))
folder.clicked()
spin(.6)
window=next(w for w in app.get_windows() if w.get_name()=="oppc")
assert not window.standalone and window.path==str(Path.home()) and window.model is not None
window.destroy()
print("WIDGET_FOLDER_OK",flush=True)
print("SESSION_OK",flush=True)
