#!/usr/bin/env python3
"""Run in the disposable Debian session under Xvfb with the staged package installed."""
import runpy, sys, os, time
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk
os.environ["LANGUAGE"]="ru"
data=runpy.run_path("/usr/bin/oppc-store",run_name="oppc_store")
store=data["store"]
app=data["Window"]()
def drain(sec):
    end=time.monotonic()+sec
    while time.monotonic()<end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(.025)
def labels():
    return "\n".join(widget.get_text() for row in app.list.get_children() if isinstance(row,Gtk.Box)
                      for widget in row.get_children() if isinstance(widget,Gtk.Label))
app.show_all()
for _ in range(500):
    if not app.busy:break
    drain(.1)
assert not app.busy and app.arch=="amd64"
print("APT",len(app.available),flush=True)
for category in [0,4]:
    app.category.set_active(category)
    for term,name in [("half life","Half-Life"),("HL1","Half-Life"),("халф-лайф","Half-Life"),("mindastry","Mindustry"),("MINDUSTRY","Mindustry"),("tux","SuperTux")]:
        app.search.set_text(term)
        app.draw_list()
        assert name in labels(),(term,labels())
app.category.set_active(1)
assert "SuperTux" not in labels()
app.category.set_active(0)
app.search.set_text("")
app.arch,app.model="armhf","Xunlong Orange Pi PC"
app.draw_list()
app.resize(805,655)
drain(1.0)
assert labels().count("Тяжело, но идёт")==2,labels()
assert "32 бит" in labels()
assert not store.performance("supertux","arm64","Xunlong Orange Pi PC")
assert not store.performance("supertux","armhf","Orange Pi PC Plus")
w=app.get_window()
Gdk.pixbuf_get_from_window(w,0,0,w.get_width(),w.get_height()).savev("/tmp/031-store.png","png",[],[])
game=runpy.run_path("/usr/bin/oppc-game")
launch=game["launch"]
with TemporaryDirectory() as tmp:
    old=os.getcwd()
    valve=Path(tmp)/"valve";valve.mkdir()
    with patch("shutil.which",side_effect=lambda n,**kwargs:"/bin/xash3d" if n=="xash3d" else None),patch.dict(launch.__globals__,{"select":lambda *args:tmp,"fail":lambda msg:sys.exit(1)}):
        try:launch("half-life")
        except SystemExit:pass
        else:raise AssertionError("Missing game data accepted")
        (valve/"liblist.gam").touch()
        assert launch("half-life")==["/bin/xash3d","-game","valve"]
        os.chdir(old)
    with patch("shutil.which",return_value=None),patch("subprocess.check_output",return_value="armhf\n"),patch.dict(launch.__globals__,{"fail":lambda msg:sys.exit(msg)}):
        try:launch("mindustry")
        except SystemExit as exc:assert "32 бит" in str(exc)
        else:raise AssertionError("Incompatible JAR accepted")
print("OPPC_STORE_OK")
