"""Run under Xvfb with temporary HOME. Arguments: unpacked DEB root, signed DEB and manifest."""
import os,sys,hashlib,shutil,tempfile,subprocess
from pathlib import Path
from unittest.mock import patch
root,deb,meta=map(Path,sys.argv[1:])
sys.path.insert(0,str(root/"usr/lib/lad"))
import github_updates as gh
import package_check as checks
import oppc_i18n
from gi.repository import GLib
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk
assert str(Path.home()).startswith("/tmp/")
m=gh.verify(meta.read_bytes())
assert m["file"]==deb.name and m["size"]==deb.stat().st_size
assert (m["version"],m["tag"]) in {("2.6-6~alpha1","v0.3.0-alpha1"),("2.6-6~alpha2","v0.3.0-alpha2"),("2.6-6~alpha3","v0.3.0-alpha3"),("2.6-6~alpha4","v0.3.0-alpha4"),("2.6-6~alpha5","v0.3.0-alpha5"),("2.6-6~alpha6","v0.3.0-alpha6")}
assert m["sha256"]==hashlib.sha256(deb.read_bytes()).hexdigest()
assert m["prerelease"]
def reject(p):
    try: checks.check(p)
    except ValueError:return
    raise AssertionError(p)
def click():
    for w in Gtk.Window.list_toplevels():
        if isinstance(w,Gtk.MessageDialog):
            w.response(Gtk.ResponseType.CANCEL)
            return False
    return True
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/deb.name
    manifest=p.with_name("OPPC-armhf.json")
    for lang in ("ru","en","zh"):
        oppc_i18n.LANGUAGE=lang
        manifest.unlink(missing_ok=True)
        shutil.copyfile(deb,p)
        Path(str(p)+".sha256").write_text("0"*64)
        digest,expected=checks.check(p)
        assert not expected and digest==m["sha256"]
        shutil.copyfile(meta,manifest)
        assert checks.check(p)==(digest,digest)
        GLib.timeout_add(200,click)
        assert not checks.confirm(digest,digest)
        if lang=="ru":assert checks.interactive(p)==(digest,digest)
        with p.open("r+b") as f:
            b=f.read(1)
            f.seek(0)
            f.write(bytes([b[0]^1]))
        reject(p)
        shutil.copyfile(deb,p)
        manifest.write_bytes(b"{}")
        reject(p)
        manifest.unlink()
        partial=p.rename(p.with_suffix(".deb.part"))
        reject(partial)
        partial.rename(p)
        def change(n,total):
            if n==total:p.write_bytes(b"changed")
        try:checks.check(p,change)
        except ValueError:pass
        else:raise AssertionError("changed file accepted")
        print(lang,"OK",flush=True)
for path in (root/"usr/bin").iterdir():
    if path.is_file() and path.read_bytes().startswith(b"#!/usr/bin/python3"):
        compile(path.read_bytes(),str(path),"exec")
print("Signed release and dialogs OK")
