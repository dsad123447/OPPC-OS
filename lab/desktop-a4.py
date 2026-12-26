"""Run in Xvfb with HOME under /tmp, argv[1] = unpacked package root."""
from pathlib import Path
import sys,os,runpy,time,subprocess
from unittest.mock import patch,Mock
assert str(Path.home()).startswith("/tmp/")
usr=Path(sys.argv[1]).resolve()/"usr"
os.environ["XDG_DATA_DIRS"]=str(usr/"share")+":/usr/share"
os.environ["PATH"]=str(usr/"bin")+":"+os.environ["PATH"]
sys.path.insert(0,str(usr/"lib/lad"))
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,GLib
import desktop_tools as dt,store
def load(name):
    code=(usr/"bin"/name).read_text().replace("/usr/share/lad/",str(usr/"share/lad")+"/")
    env={"__name__":"test"}
    exec(compile(code,name,"exec"),env)
    return env
s=load("lad-start")
app=s["Start"]()
app.register(None)
app.activate()
assert app.rows and app.deck.get_visible_child_name()=="pins"
assert len(app.tiles.get_children())==len(app.rows)
app.entry.set_text("OPPC")
app.refresh()
assert app.deck.get_visible_child_name()=="list"
app.switch(None,0)
assert app.deck.get_visible_child_name()=="pins"
app.window.destroy()
print("Start OK")
desktop=Path.home()/"Desktop"
path=dt.desktop_shortcut(usr/"share/applications/oppc-store.desktop",desktop)
assert dt.link_app(path).get_icon()
path.write_text("bad")
try:dt.link_app(path)
except ValueError:pass
else:raise AssertionError()
print("Shortcut OK")
u=load("oppc-updates")
def power_test(update):
    def read(*cmd):return 's "yes"' if cmd[-1]=="CanSuspend" else 's "no"'
    with patch.object(u["github"],"check",return_value=("",update,b"")),patch.object(subprocess,"Popen") as popen:
        u["version"]=lambda:"2.6-6~alpha4"
        u["read"]=read
        u["power"]()
        def end():
            win=next(w for w in Gtk.Window.list_toplevels() if w.get_visible())
            labels=[x.get_label() for x in win.get_child().get_children() if isinstance(x,Gtk.Button)]
            test.append(len(labels))
            win.destroy()
            return False
        test=[]
        GLib.timeout_add(450,end)
        Gtk.main()
        assert test==[6 if update else 4],test
        popen.assert_not_called()
power_test(None)
power_test({"tag":"test"})
for result,new,count in ((0,"b",1),(1,"b",0),(0,"a",0),(0,"c",0)):
    w=Mock(current="a",action="github-update",power_request=("reboot","b"))
    w.proc.poll.return_value=result
    w.refresh.side_effect=lambda:setattr(w,"current",new)
    with patch.object(subprocess,"Popen") as run:
        u["Center"].done(w)
        assert run.call_count==count
print("Power OK")
game=load("oppc-game")
with patch.object(game["shutil"],"which",return_value="/usr/games/dsda-doom"),patch.object(Path,"is_file",return_value=True):
    game["select"]=Mock(side_effect=["1","640x480"])
    assert game["launch"]("freedoom")==["/usr/games/dsda-doom","-iwad","/usr/share/games/doom/freedoom1.wad","-geom","640x480w"]
with patch.object(store,"candidates",return_value={"freedoom":"1"}):
    assert "dsda-doom" in store.transaction("store","freedoom","1")
    try:store.transaction("store","other","1")
    except ValueError:pass
    else:raise AssertionError()
print("Games OK")
shop=load("oppc-store")
with patch.object(shop["Window"],"load"):
    w=shop["Window"]()
    w.category.set_active(4)
    w.draw_list()
    assert len(w.list.get_children())>=7
print("Store OK")
with patch.object(shop["grp"],"getgrnam",return_value=Mock(gr_gid=17)),patch.object(os,"getgroups",return_value=[17]),patch.object(shop["update_window"],"run",return_value=0) as admin,patch.object(w,"load"):
    w.admin("store","freedoom","1")
    w.admin("update")
    assert admin.call_count==2
    assert admin.call_args_list[0].args[0]==["/usr/lib/lad/store-transaction","store","freedoom","1"]
    assert admin.call_args.args[0]==["/usr/bin/apt-get","update"]
print("Store session OK")
f=load("oppc-home")
import tempfile
with tempfile.TemporaryDirectory() as d:
    native=Path(d)/"demo.elf"
    native.write_bytes(b"\x7fELF")
    native.chmod(0o755)
    with patch.object(f["subprocess"],"Popen") as process,patch.object(Gtk,"MessageDialog") as dialog:
        dialog.return_value.run.return_value=Gtk.ResponseType.OK
        f["Explorer"].open(Mock(),str(native))
        assert process.call_args.args[0]==[str(native)]
        process.reset_mock()
        native.chmod(0o644)
        f["Explorer"].open(Mock(),str(native))
        process.assert_not_called()
print("Open routing OK")
