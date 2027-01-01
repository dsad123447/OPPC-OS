"""Exercise the Files keyboard handler without GTK or user data."""
import runpy,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

class Entry:
    def __init__(self,text):self.text=text
    def get_text(self):return self.text
    def set_text(self,text):self.text=text

gtk=SimpleNamespace(Window=object,Entry=Entry)
gdk=SimpleNamespace(keyval_name=lambda key:key,ModifierType=SimpleNamespace(CONTROL_MASK=1,SHIFT_MASK=2,MOD1_MASK=4))
modules={name:Mock() for name in ("gi","gi.repository","desktop_tools","visual","storage")}
modules["gi.repository"].Gtk=gtk
modules["gi.repository"].Gdk=gdk
modules["oppc_i18n"]=SimpleNamespace(t=lambda ru,en,zh:en)
script=Path(__file__).resolve().parents[1]/"source/desktop/usr/bin/oppc-home"
with patch.dict(sys.modules,modules),patch.object(sys,"path",sys.path.copy()),patch.object(Path,"home",return_value="/home/demo"):
    app=runpy.run_path(str(script))

Explorer=app["Explorer"]
w=Explorer.__new__(Explorer)
w.history=SimpleNamespace(path="/demo")
w.address=Entry("/unfinished")
w.query="plan"
w.folded_names=["plan","other"]
w.search=Entry(w.query)
w.filtered,w.count,w.reload=Mock(),Mock(),Mock()
w.tree,w.grid,w.model=Mock(),Mock(),Mock()
w.icons=False
w.get_focus=lambda:w.address
escape=SimpleNamespace(keyval="Escape",state=0)
assert w.keys(None,escape)
w.reload.assert_not_called()
assert w.address.text=="/demo" and w.search.text==w.query=="plan"
w.tree.grab_focus.assert_called_once()
w.icons=True
w.get_focus=lambda:w.search
assert w.keys(None,escape)
w.reload.assert_not_called()
assert w.search.text==w.query==""
w.refilter()  # A delayed Gtk.SearchEntry signal must not trigger a second pass.
w.filtered.refilter.assert_called_once()
for q,calls in (("p",2),("pl",2),("PLAN",2),("plans",3),("nothing",3)):
    w.search.set_text(q)
    w.refilter()
    assert w.query==q.casefold() and w.filtered.refilter.call_count==calls
w.folded_names=None  # Large directories fall back to GTK filtering.
w.search.set_text("")
w.refilter()
assert w.filtered.refilter.call_count==4
w.grid.grab_focus.assert_called_once()
w.get_focus=lambda:w.address
for dashboard,label in (("@pc","This PC"),("@disks","Drives")):
    w.history.path=dashboard
    w.address.set_text("/unfinished")
    assert w.keys(None,escape) and w.address.text==label
w.reload.assert_not_called()
w.grid.grab_focus.assert_called_once()
assert w.keys(None,SimpleNamespace(keyval="F5",state=0))
w.reload.assert_called_once()
print("FILES_ESCAPE_OK")
