"""Exercise shortcut collisions in a disposable directory without GTK."""
import os
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch

lib=Path(__file__).resolve().parents[1]/"source/desktop/usr/lib/lad"
sys.path.insert(0,str(lib))
import desktop_tools as dt

with TemporaryDirectory() as tmp, patch.object(dt,"STATE",Path(tmp)/"state"):
    root=Path(tmp)
    entry=root/"app.desktop"
    entry.touch()
    desktop=root/"Desktop"
    desktop.mkdir()
    for i in range(1,65):
        name="App" if i==1 else f"App ({i})"
        (desktop/(name+".desktop")).write_bytes(b"custom")

    link=os.link
    def competing_link(source,target):
        if target.name=="App (65).desktop":
            target.write_bytes(b"concurrent")
        link(source,target)

    with patch.object(dt,"registered_app"), patch.object(dt,"launcher_text",return_value="launcher") as render, \
            patch.object(os,"link",competing_link):
        created=dt.desktop_shortcut(entry,desktop,"App")
    assert created.name=="App (66).desktop" and created.read_bytes()==b"launcher"
    assert (desktop/"App.desktop").read_bytes()==b"custom"
    assert (desktop/"App (65).desktop").read_bytes()==b"concurrent"
    assert not list(desktop.glob(".oppc-*"))
    assert render.call_count==2,render.call_count

    pins=root/"pins.json"
    pins.write_text("original")
    make=dt.tempfile.NamedTemporaryFile
    def full(*a,**kw):
        stream=make(*a,**kw)
        stream.write=Mock(side_effect=OSError("disk full"))
        return stream
    with patch.object(dt.tempfile,"NamedTemporaryFile",full):
        try:dt.save(pins,"replacement")
        except OSError as exc:assert str(exc)=="disk full"
        else:raise AssertionError("write should fail")
    assert pins.read_text()=="original" and not list(root.glob(".oppc-*"))

    old=desktop/"App.oppc"
    old.write_bytes(b"user data")
    with patch.object(dt,"link_app") as lookup:
        dt.migrate_link(old)
        lookup.assert_not_called()
    assert old.read_bytes()==b"user data"
    assert (desktop/"App.desktop").read_bytes()==b"custom"

    session=runpy.run_path(str(lib/"session-desktop"))
    # A trailing blank is part of a Linux directory name.
    requested=root/"Desktop "
    with patch.dict(sys.modules,{"gi.repository":Mock()}), \
            patch.object(dt.subprocess,"check_output",return_value=str(requested)+"\n"), \
            patch.object(Path,"glob",autospec=True,return_value=[]) as scan:
        session["refresh_icons"]()
        scan.assert_called_once_with(requested,"*.oppc")
print("Shortcut collisions, concurrent creation, migration and desktop path OK")
