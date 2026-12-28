"""Run only in a disposable Xvfb session, with an empty temporary HOME."""
import os,runpy,sys,time,subprocess
from pathlib import Path
base=Path.home()
assert str(base).startswith("/tmp/") and not (base/"Documents").exists()
config=base/".config"
config.mkdir(exist_ok=True)
with (config/"user-dirs.dirs").open("w") as f:
    for n in ["Desktop","Downloads","Documents","Pictures","Music","Videos"]:
        (base/n).mkdir()
        f.write('XDG_'+("DOWNLOAD" if n=="Downloads" else n.upper())+'_DIR="$HOME/'+n+'"\n')
for n in ("OPPC.txt","Photo.jpg","资料.txt",".test","План.txt"):(base/"Documents"/n).write_text("abc")
(base/"Documents"/"Projects").mkdir()
lang=os.environ["LANGUAGE"]=os.environ.get("QA_LANG","ru")
if "--checkout" in sys.argv:
    usr=Path(__file__).resolve().parents[1]/"source/desktop/usr"
    script=usr/"bin/oppc-home"
    code=script.read_text().replace("/usr/lib/lad",str(usr/"lib/lad"))
    code=code.replace("/usr/share/lad/",str(usr/"share/lad")+"/")
    app={"__name__":"filesqa","__file__":str(script)}
    exec(compile(code,str(script),"exec"),app)
else:
    app=runpy.run_path("/usr/bin/oppc-home",run_name="filesqa")
Gtk,Gdk,GLib=map(app.get,("Gtk","Gdk","GLib"))
def spin(t=1,until=None):
    end=time.monotonic()+t
    while time.monotonic()<end:
        while Gtk.events_pending():Gtk.main_iteration_do(False)
        if until and until():return
        time.sleep(.04)
    if until:raise RuntimeError("timed out")
def snap(name):
    if os.environ.get("QA_SCREEN"):
        spin(1)
        win=w.get_window()
        Gdk.pixbuf_get_from_window(win,0,0,win.get_width(),win.get_height()).savev(os.environ["QA_SCREEN"],"png",[],[])
        return
    if "--checkout" in sys.argv:return
    spin(1)
    win=Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(win,0,0,1000,640).savev("/tmp/OPPC-v0.2.8-Preview-"+name+".png","png",[],[])
w=app["Explorer"]()
spin(30,lambda:w.cards and not w.busy)
print("VOLUMES",len(w.cards),flush=True)
def sample():
    return [dict(name="mmcblk0p1",mountpoint="/",hot=False,fstype="ext4",fssize=30*1024**3,fsavail=24*1024**3,path="/dev/mmcblk0p1"),dict(name="sda1",mountpoint="/media/USB",hot=True,label="USB",model="USB Flash",bus="usb",fstype="exfat",fssize=16*1024**3,fsavail=6*1024**3,path="/dev/sda1")]
app["Explorer"].fetch_disks.__globals__["volumes"]=sample
w.cards=sample()
w.sidebar()
w.dashboard()
snap("files" if lang=="ru" else "files-"+lang)
assert app["COMPUTER"]=={"ru":"Этот компьютер","en":"This PC","zh":"此电脑"}[lang]
if lang!="ru":
    print("FILES_TRANSLATION_OK",lang,flush=True)
    if "--checkout" not in sys.argv:sys.exit()
class FakeMount:
    def get_root(self):return app["Gio"].File.new_for_path("/media/USB")
    def can_unmount(self):return True
    def unmount_with_operation(self,*args):calls.append("unmount")
class FakeVolume:
    def get_identifier(self,name):return "/dev/sda1"
    def get_mount(self):return FakeMount() if calls else None
    def can_mount(self):return True
    def mount(self,*args):calls.append("mount")
class FakeMonitor:
    def get_volumes(self):return [FakeVolume()]
real=w.devices
w.devices=FakeMonitor()
calls=[]
w.mount(sample()[0],True)
assert not calls
w.mount(dict(sample()[1],mountpoint=None),False)
w.mount(sample()[1],True)
assert calls==["mount","unmount"]
w.devices=real
print("MOCK_MOUNT_OK",flush=True)
w.go(app["DISKS"])
spin()
assert w.path=="@disks"
w.walk(-1)
p=str(base/"Documents")
w.new_tab(p)
spin(18,lambda:len(w.model)==5)
assert len(w.tabs)==2
w.search.set_text("план")
spin(2)
assert len(w.filtered)==1
if "--checkout" in sys.argv:
    from types import SimpleNamespace
    escape=SimpleNamespace(keyval=Gdk.KEY_Escape,state=0)
    token=w.cancel
    w.address.grab_focus()
    w.address.set_text("/unfinished")
    assert w.keys(w,escape)
    assert w.address.get_text()==p and w.search.get_text()=="план"
    assert len(w.filtered)==1 and w.cancel is token
    w.search.grab_focus()
    assert w.keys(w,escape)
    assert len(w.filtered)==5 and w.cancel is token
    print("GTK_ESCAPE_OK",flush=True)
else:
    w.search.set_text("")
spin(1)
w.toggle_hidden()
spin(15,lambda:len(w.model)==6)
w.toggle_hidden()
spin(15,lambda:len(w.model)==5)
w.toggle_view()
w.grid.select_all()
assert len(w.selected())==5
w.toggle_view()
w.pin(p)
w.pin(p)
w.sort(5,w.tree.get_column(1))
spin()
w.tree.get_selection().select_all()
assert len(w.selected())==5
w.tree.get_selection().unselect_all()
idx=next(i for i,r in enumerate(w.filtered) if r[1]=="OPPC.txt")
w.tree.get_selection().select_path(Gtk.TreePath.new_from_indices([idx]))
assert len(w.selected())==1
w.copy(False)
w.go(str(base/"Downloads"))
spin()
w.paste()
spin(50,lambda:(base/"Downloads"/"OPPC.txt").is_file())
assert (base/"Downloads"/"OPPC.txt").read_text()=="abc"
spin(8,lambda:len(w.model)==1)
w.tree.get_selection().select_all()
w.copy(True)
w.new_tab(str(base/"Music"))
spin(2)
w.paste()
spin(25,lambda:(base/"Music"/"OPPC.txt").is_file() and not (base/"Downloads"/"OPPC.txt").exists())
w.close_tab(w.history)
w.walk(-1)
spin(10,lambda:len(w.model)==5)
r=w.tree.get_cell_area(Gtk.TreePath.new_first(),w.tree.get_column(0))
x,y=w.tree.get_bin_window().get_origin()[-2:]
subprocess.run(["xdotool","mousemove",str(x+40),str(y+r.y+10),"click","3"],check=True)
spin(2)
assert w.active_menu.get_visible() and w.selected()
w.active_menu.popdown()
w.close_tab(w.history)
assert w.path=="@pc" and len(w.tabs)==1
if "--checkout" in sys.argv:
    bulk=base/"bulk"
    bulk.mkdir()
    for i in range(600):(bulk/f"test-{i}.txt").touch()
    for name in ("计划.txt","План.txt"):(bulk/name).touch()
    w.go(str(bulk))
    spin(45,lambda:len(w.model)==602)
    assert all(row[4] and row[3] for row in w.model)
    for query,matches in (("test-",600),("TEST-59",11),("нет",0),("空",0),("计划",1),("план",1),("",602)):
        w.search.set_text(query)
        w.refilter()
        assert len(w.filtered)==matches
    print("FILES_SEARCH_OK",lang,len(w.model),flush=True)
    w.reload()
    w.go(str(base/"Music"))
    spin(20,lambda:len(w.model)==1)
    spin(.6)
    assert len(w.model)==1 and w.model[0][1]=="OPPC.txt"
    if hasattr(w,"folded_names"):assert w.folded_names==["oppc.txt"]
    w.changed()
    w.hardware()
    GLib.idle_add(w.destroy)
    Gtk.main()
    assert w.dead and not w.disk_timer and not w.refresh_timer
print("FILES_UI_OK",flush=True)
