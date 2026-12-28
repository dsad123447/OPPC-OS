"""Run in Debian Xvfb with the candidate files staged under /usr. No APT, no install."""
import hashlib, os, runpy, sys, tempfile, time
from pathlib import Path
from unittest.mock import Mock, patch

folder=Path(sys.argv[1]).resolve()
pkg=folder/"OPPC-v0.3.2-Dev1-armhf.deb"
other=folder/"OPPC-v0.3.2-Dev1-amd64.deb"
digest=hashlib.sha256(pkg.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as home:
    os.environ.update(HOME=home,XDG_CONFIG_HOME=home,LANGUAGE="ru")
    env=runpy.run_path("/usr/bin/oppc-updates",run_name="test_local")
    gtk,checks=env["Gtk"],env["checks"]
    from gi.repository import Gdk
    read=env["read"]
    def query(*cmd):
        if cmd==("dpkg","--print-architecture"):return "armhf"
        if cmd[0]=="dpkg-query":return "2.6-7~dev2"
        return read(*cmd)
    with patch.dict(env["inspect"].__globals__,read=query):
        for old in ("2.6-6~alpha6","2.6-7~dev1","2.6-7~dev2"):
            assert env["inspect"](pkg,old)==("2.6-8~dev1",digest)
        for file,installed in ((other,"2.6-7~dev2"),(pkg,"2.6-8~dev1"),(pkg,"2.6-8")):
            try:env["inspect"](file,installed)
            except ValueError:pass
            else:raise AssertionError((file,installed))
        w=env["Center"]()
        w.start=Mock()
        picker=Mock()
        picker.run.return_value=gtk.ResponseType.ACCEPT
        picker.get_filename.return_value=str(pkg)
        for agree in (False,True):
            with patch.object(gtk.FileChooserNative,"new",return_value=picker),patch.object(checks,"confirm",return_value=agree) as ask:
                w.choose()
                end=time.monotonic()+50
                while not ask.called and time.monotonic()<end:
                    while gtk.events_pending():gtk.main_iteration()
                    time.sleep(.025)
                assert ask.call_count==1,w.status.get_text()
                assert ask.call_args.args[:2]==(digest,None)
                if agree:w.start.assert_called_once_with("desktop-update",str(pkg),digest)
                else:w.start.assert_not_called()
        print("LOCAL_032_OK version arch reject-repeat reject-downgrade digest cancel handoff",flush=True)
        with patch.dict(env["inspect"].__globals__,version=lambda:"2.6-8~dev1"):
            w.refresh()
            assert "v0.3.2 Dev 1" in w.title.get_text()
        button=next(b for b in w.buttons if isinstance(b,gtk.Button) and "Выбрать обновление" in (b.get_label() or ""))
        button.grab_focus()
        end=time.monotonic()+1
        while time.monotonic()<end:
            while gtk.events_pending():gtk.main_iteration()
            time.sleep(.025)
        win=w.get_window()
        Gdk.pixbuf_get_from_window(win,0,0,win.get_width(),win.get_height()).savev("local-032.png","png",[],[])
        print("LOCAL_UI_OK",flush=True)
