#!/usr/bin/python3
"""Real pointer input in an isolated Xvfb/Openbox session only."""
from pathlib import Path
import os,sys,time,runpy,subprocess
assert os.environ.get("OPPC_XVFB_BENCH")=="1" and Path.home().parent==Path("/tmp")
assert os.environ["DISPLAY"].startswith(":")
sys.path.insert(0,"/usr/lib/lad")
mod=runpy.run_path("/usr/lib/lad/widgets",run_name="drag_test")
Gtk,GLib,Gdk=mod["Gtk"],mod["GLib"],mod["Gdk"]
app=mod["Widgets"]()
assert app.register() and not app.get_is_remote()
calls=[]
app.release_card.__globals__["open_app"]=lambda *args:calls.append(args)
os.environ["OPPC_WIDGETS_DESKTOP"]="1"
app.activate()
ctx=GLib.MainContext.default()
def spin(t=.5):
    end=time.monotonic()+t
    while time.monotonic()<end:
        if not ctx.iteration(False):time.sleep(.006)
    Gdk.Display.get_default().sync()
def mouse(*args):
    p=subprocess.Popen(["xdotool",*map(str,args)])
    limit=time.monotonic()+8
    while p.poll() is None:
        assert time.monotonic()<limit
        spin(.04)
    assert p.returncode==0
    spin()
def at(key):
    return tuple(app.windows[key].get_position())
def snap(name):
    spin()
    root=Gdk.get_default_root_window()
    pix=Gdk.pixbuf_get_from_window(root,0,0,root.get_width(),root.get_height())
    pix.savev(name+".png","png",[],[])
spin(1)
app.update("cards",list(mod["NAMES"]))
spin(1)
def drag(k,offset,dest):
    old=at(k)
    x,y=offset
    mouse("mousemove",old[0]+x,old[1]+y,"mousedown",1,"sleep",.15,
          "mousemove",old[0]+x+17,old[1]+y+8,"sleep",.15,
          "mousemove",dest[0]+x,dest[1]+y,"sleep",.15,"mouseup",1)
    print("MOVE",k,old,at(k),dest,calls,flush=True)
    assert all(abs(a-b)<=1 for a,b in zip(at(k),dest)),k
    assert not calls
drag("clock",(75,49),(920,42))
drag("week",(114,78),(920,172))
drag("system",(158,54),(920,312))
drag("folders",(63,23),(202,530))
assert len(app.options["positions"])==4
before={k:at(k) for k in app.windows}
app.options=mod["read_options"]()
app.render()
spin(1)
assert {k:at(k) for k in app.windows}==before
snap("free")
x,y=at("clock")
mouse("mousemove",x+63,y+47,"click",1)
assert calls==[("oppc-clock",)],calls
calls.clear()
x,y=at("week")
mouse("mousemove",x+291,y+28,"click",1)
assert app.week_offset==1,app.week_offset
app.change_week(0)
x,y=at("folders")
mouse("mousemove",x+50,y+24,"click",3)
assert app.controls and app.reset.get_sensitive()
snap("moving")
app.reset.clicked()
assert mod["read_options"]()["positions"]=={}
app.controls.destroy()
spin(.6)
assert len({at(k)[0] for k in app.windows})==1
print("DRAG_OK",flush=True)
def layout_ok():
    spin(.6)
    left,top,width,height=app.geometry
    places=[]
    for k,w in app.windows.items():
        x,y=at(k)
        a,b=w.get_size()
        assert left<=x<=left+width-a and top<=y<=top+height-b,(k,x,y,a,b)
        assert all(x>=r or x+a<=p or y>=d or y+b<=q for p,q,r,d in places),(k,x,y,places)
        places.append((x,y,x+a,y+b))
    print("LAYOUT",places,flush=True)
layout_ok()
app.activate()
pop=app.choose_form("clock")
spin()
pop.get_child().get_children()[2].clicked()
spin()
assert app.windows["clock"].shape_name=="tile"
pop=app.choose_form("clock")
spin()
row=pop.get_child().get_children()[-1]
row.get_children()[-1].clicked()
spin()
assert app.options["sizes"]["clock"]==115
pop.popdown()
spin()
app.update("shapes",dict(clock="tile",week="tile",system="strip",folders="wide"))
app.update("positions",dict(clock=[.955,.055],week=[.95,.58],system=[.46,.06],folders=[.46,.91]))
layout_ok()
assert len(app.numbers)==42
app.change_week(1)
assert app.week_offset==1
app.change_week(0)
pop=app.choose_form("week")
spin(5)
snap("forms")
pop.popdown()
app.controls.destroy()
spin()
layout_ok()
snap("custom")
assert app.options==mod["read_options"]()
app.update("positions",{})
for form in ("tile","strip","wide"):
    app.update("shapes",dict.fromkeys(mod["NAMES"],form))
    for size in (85,100,115):
        app.update("sizes",dict.fromkeys(mod["NAMES"],size))
        layout_ok()
        if size==100:
            spin(5)
            snap("form-"+form)
print("SHAPES_OK",flush=True)
