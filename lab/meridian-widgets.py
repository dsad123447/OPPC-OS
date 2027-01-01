#!/usr/bin/python3
import time,os,json,runpy,sys,resource
from pathlib import Path
assert os.environ['HOME'].startswith('/tmp/')
sys.path.insert(0,"/usr/lib/lad")
mod=runpy.run_path("/usr/lib/lad/widgets",run_name="widgetbench")
Gtk,Gdk,GLib=mod['Gtk'],mod['Gdk'],mod['GLib']
app=mod['Widgets']()
assert app.register() and not app.get_is_remote()
os.environ['OPPC_WIDGETS_DESKTOP']='1'
app.activate()
ctx=GLib.MainContext.default()
def settle(sec=.6):
    deadline=time.monotonic()+sec
    while time.monotonic()<deadline:
        if not ctx.iteration(False):time.sleep(.01)
    Gdk.Display.get_default().sync()
def snap(name):
    settle(.9)
    root=Gdk.get_default_root_window()
    pix=Gdk.pixbuf_get_from_window(root,0,0,root.get_width(),root.get_height())
    pix.savev(name+".png","png",[],[])
    regions=[]
    for key,w in app.windows.items():
        x,y=w.get_position()
        width,height=w.get_size()
        assert 0<=x and 0<=y and x+width<=root.get_width() and y+height<=root.get_height(),(name,key,x,y,width,height)
        if regions:assert regions[-1][1]+regions[-1][3]<=y,(name,regions,y)
        regions.append([x,y,width,height])
    print(name,regions,flush=True)
snap("start")
assert app.clock_job and not app.load_job
app.change_week(1)
assert app.week_offset==1
app.change_week(0)
assert app.week_offset==0
app.activate()
snap("settings")
app.set_buttons[2].clicked()
assert app.load_job
app.colors[1].clicked()
app.toggles["ampm"].set_active(True)
app.toggles["right"].set_active(True)
snap("monitor")
app.toggles["week"].set_active(True)
app.toggles["folders"].set_active(True)
app.colors[2].clicked()
snap("full")
app.toggles["right"].set_active(False)
app.toggles["ampm"].set_active(False)
app.colors[0].clicked()
snap("ocean")
app.controls.destroy()
snap("all")
assert mod['read_options']()==app.options
app.update("positions",{"clock":[1,1]})
settle()
left,top,width,height=app.geometry
w=app.windows["clock"]
x,y=w.get_position()
assert x+w.get_size()[0]==left+width and y+w.get_size()[1]==top+height
assert mod['read_options']()["positions"]=={"clock":[1,1]}
app.update("positions",{})
def check_layout():
    settle(.5)
    placed=[]
    for key,w in app.windows.items():
        x,y=w.get_position()
        a,b=w.get_size()
        if w.shape_name=="tile":assert abs(a-b)<2,(key,a,b)
        assert left<=x<=left+width-a and top<=y<=top+height-b,(key,x,y,a,b)
        assert all(x>=r or x+a<=p or y>=d or y+b<=q for p,q,r,d in placed),(key,x,y,placed)
        placed.append((x,y,x+a,y+b))
    print("FIT",placed,flush=True)
for shape in ("strip","tile","wide"):
    app.update("shapes",dict.fromkeys(mod["NAMES"],shape))
    for size in (85,100,115):
        app.update("sizes",dict.fromkeys(mod["NAMES"],size))
        check_layout()
app.activate()
app.set_buttons[0].clicked()
assert not app.load_job
app.toggles["clock"].set_active(False)
assert not app.windows and not app.load_job and not app.clock_job
assert mod['read_options']()['cards']==[]
app.controls.destroy()
mod["CONFIG"].write_text('{"positions":{"week":[-3,1],"clock":[true,0],"folders":[0.15,0.8],"system":"bad"}}')
assert mod["read_options"]()["positions"]=={"folders":[.15,.8]}
print("WIDGET_QA_OK")
