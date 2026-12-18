import sys,os,runpy,gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from gi.repository import Gtk,Gdk,GLib
sys.argv=["oppc-welcome","--first"]
ns=runpy.run_path("/usr/bin/oppc-welcome",run_name="Wizard")
w=ns["Welcome"]()
assert "v0.2.8 Alpha Preview" in w.get_title()
gate=runpy.run_path("/usr/bin/oppc-greeter",run_name="GateTest")
class Mock:
    def connect(self,*args):pass
    def cancel_autologin(self):pass
    def get_autologin_user_hint(self):return "Guest"
    def get_lock_hint(self):return False
    def authenticate(self,name):assert name=="ALEX";return True
    def authenticate_autologin(self):return True
    def respond(self,value):assert value=="Aа123456";return True
    def get_is_authenticated(self):return False
def capture(name):
    screen=Gdk.get_default_root_window()
    image=Gdk.pixbuf_get_from_window(screen,0,0,screen.get_width(),screen.get_height())
    image.savev("/tmp/OPPC-v0.2.8-Preview-"+name+".png","png",[],[])
def check():
    global g
    import subprocess
    yield 3600
    capture("welcome")
    def click(widget,button):
        x,y=widget.translate_coordinates(w,widget.get_allocated_width()//2,widget.get_allocated_height()//2)
        subprocess.run(["xdotool","mousemove",str(x),str(y),"click",str(button)],check=True)
    click(w.lang_buttons[1],1)
    yield 700
    assert w.language.get_active_id()=="en",w.language.get_active_id()
    capture("en")
    subprocess.run(["xdotool","key","F2"],check=True)
    yield 1200
    assert w.assist.active()
    for button in (1,3):
        click(w.assist.pad,button)
        yield 600
    print("MOUSE",w.assist.counts,flush=True)
    assert w.assist.counts==[1,1]
    capture("input")
    subprocess.run(["xdotool","key","F5","Escape","3"],check=True)
    yield 900
    assert not w.assist.active()
    assert w.language.get_active_id()=="zh"
    assert [btn.get_active() for btn in w.lang_buttons]==[False,False,True]
    yield 1500
    capture("zh")
    w.lang_buttons[0].clicked()
    w.next.clicked()
    assert w.index==3 and w.region.zone.get_active_id()=="Europe/Moscow"
    yield 1600
    capture("region")
    assert w.region.country.set_active_id("CN")
    assert w.region.zone.get_active_id()=="Asia/Shanghai"
    assert w.region.country.set_active_id("RU")
    assert w.region.zone.set_active_id("Asia/Yekaterinburg")
    w.next.clicked()
    assert w.zone_id=="Asia/Yekaterinburg" and w.index==1
    w.back.clicked()
    assert w.region.zone.get_active_id()=="Asia/Yekaterinburg"
    w.next.clicked()
    print("REGION_OK",flush=True)
    for e,v in zip(w.fields,["ALEX","abc12345","abc12346"]):e.set_text(v)
    w.next.clicked()
    assert w.index==1 and w.error.get_text()
    w.mode.set_active_id("limited")
    assert not w.fields[1].get_visible() and not w.fields[1].get_text()
    w.mode.set_active_id("password")
    yield 900
    capture("account")
    w.hide()
    g=gate["Gate"](Mock(),["ALEX","Guest"])
    yield 2500
    capture("clock")
    g.reveal()
    yield 1200
    capture("login")
    g.peek.set_active(True)
    assert g.secret.get_visibility()
    g.secret.set_text("Aа123456")
    g.login()
    g.prompt(g.dm,"Password",gate["LightDM"].PromptType.SECRET)
    assert not g.secret.get_text()
    g.complete(g.dm)
    assert not g.busy and g.alert.get_text()
    g.users.set_active_id("Guest")
    assert not g.secret.get_visible()
    g.login()
    assert g.busy
    print("GATE_OK",flush=True)
    Gtk.main_quit()
steps=check()
def step():
    try:GLib.timeout_add(next(steps),step)
    except StopIteration:pass
    except Exception:
        import traceback
        traceback.print_exc()
        os._exit(1)
    return False
GLib.idle_add(step)
Gtk.main()
