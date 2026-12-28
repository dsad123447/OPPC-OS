"""Test an extracted updater with the candidate DEB and OPPC-armhf.json.
Optionally supply a captured public GitHub releases list as the fourth argument.
Use real OpenSSL and dpkg-deb, substituting network, host CPU and APT."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile
import time
from unittest.mock import patch

root,deb,envelope = map(Path,sys.argv[1:4])
lib=root/"usr/lib/lad"
sys.path.insert(0,str(lib))
import github_updates as gh

raw=envelope.read_bytes()
signed=gh.verify(raw)
body=deb.read_bytes()
assert hashlib.sha256(body).hexdigest()==signed["sha256"]
assert len(body)==signed["size"] and deb.name==signed["file"]
for field in ("Package","Architecture","Version"):
    assert sp.check_output(["dpkg-deb","-f",str(deb),field],text=True).strip()==signed[field.lower()]
bad=json.loads(raw)
bad["data"]=base64.b64encode(base64.b64decode(bad["data"])+b" ").decode()
broken=json.dumps(bad).encode()

def rejected(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("Unexpected acceptance")

rejected(lambda:gh.verify(broken))
for url in ("http://github.com/file","https://api.github.com.example.org/",
            "https://github.com@localhost/","file:///tmp/x"):
    rejected(lambda:gh.validate_url(url))

manifest="OPPC-armhf.json"
release={"tag_name":signed["tag"],"draft":False,"prerelease":signed["prerelease"],
    "published_at":"2026-12-19T20:00:00Z","assets":[
        {"name":manifest,"size":len(raw),"state":"uploaded"},
        {"name":signed["file"],"size":len(body),"state":"uploaded","digest":"sha256:"+signed["sha256"]}]}
old=dict(release,published_at="2025-05-01T00:00:00Z",prerelease=False)
preview=dict(release,prerelease=True)
releases=[old,preview,dict(preview,draft=True,published_at="2027-01-01T00:00:00Z")]
assert gh.latest(releases,True)==preview and gh.latest(releases,False)==old
assert gh.latest([dict(preview,assets=[])],True) is None
files={gh.API:json.dumps([release]).encode(),gh.asset(release,manifest,8192):raw,
       gh.asset(release,signed["file"],gh.lan.MAX):body}
if len(sys.argv)>4:
    public=json.loads(Path(sys.argv[4]).read_bytes())
    published=gh.latest(public,True)
    assert published and published["tag_name"]==signed["tag"]
    assert gh.asset(published,manifest,8192) in files
    files[gh.API]=json.dumps([published]).encode()

class MockOpener:
    def open(self,req,timeout):
        f=io.BytesIO(files[req.full_url])
        f.status=200
        f.headers={"Content-Length":str(len(files[req.full_url]))}
        return f

current=os.environ.get("OPPC_TEST_FROM","2.6-4~preview1")
print("UPGRADE",current,"->",signed["version"],signed["tag"],flush=True)
real_read=sp.check_output
def read(args,**kw):
    if list(args)==["dpkg","--print-architecture"]: return "armhf\n"
    if args[0]=="dpkg-query":return current+"\n"
    return real_read(args,**kw)

with tempfile.TemporaryDirectory() as directory,patch.object(gh.urllib.request,"build_opener",return_value=MockOpener()),patch.object(sp,"check_output",read):
    os.environ["XDG_CONFIG_HOME"]=directory
    p=Path(directory)/"update.deb"
    url,m,env=gh.check(current,True)
    assert env==raw and m==signed
    assert gh.check(signed["version"],True)[1] is None
    assert gh.check("99.0",True)[1] is None
    if signed["prerelease"]:rejected(lambda:gh.check(current,False))
    for content in (body[:-1],body+b"x",body[:-1]+bytes([body[-1]^1])):
        files[url]=content
        rejected(lambda:gh.download(url,raw,p))
        assert not p.exists()
    files[url]=body
    gh.download(url,raw,p)
    assert p.read_bytes()==body
    print("SIGNATURE + FILTERS + INTEGRITY + DOWNGRADE OK",flush=True)

    ui=runpy.run_path(str(root/"usr/bin/oppc-updates"),run_name="UpdateTest")
    Gtk=ui["Gtk"]
    from gi.repository import Gdk
    w=ui["Center"]()
    assert w.preview.get_sensitive() and not w.host.get_sensitive()
    w.preview.set_active(True)
    def settle():
        until=time.monotonic()+90
        while time.monotonic()<until:
            while Gtk.events_pending():Gtk.main_iteration()
            if w.preview.get_sensitive():return
            time.sleep(.04)
        raise AssertionError(w.status.get_text())
    settle()
    assert w.get_size()[0]<=800 and w.get_size()[1]<=480,w.get_size()
    lang=os.environ["LANGUAGE"]
    old_version=current
    current=signed["version"]
    w.refresh()
    w.preview.grab_focus()
    for _ in range(5):
        time.sleep(.04)
        while Gtk.events_pending():Gtk.main_iteration()
    win=w.get_window()
    Gdk.pixbuf_get_from_window(win,0,0,win.get_width(),win.get_height()).savev(
        "updates-"+lang+".png","png",[],[])
    current=old_version
    w.refresh()
    seen=[]
    def install(action,path,digest,signature):
        assert action=="github-update" and Path(path).read_bytes()==body
        assert digest==signed["sha256"] and base64.b64decode(signature)==raw
        seen.append(action)
        w.finish("OK")
    w.start=install
    with patch.object(Gtk.MessageDialog,"run",return_value=Gtk.ResponseType.CANCEL):
        w.check_github()
        settle()
        assert not seen and not w.tmp
    with patch.object(Gtk.MessageDialog,"run",return_value=Gtk.ResponseType.OK):
        w.check_github()
        settle()
        assert seen==["github-update"] and w.tmp is None,w.status.get_text()
    print("GTK OFFER + CANCEL + DOWNLOAD + HANDOFF",lang,w.get_size(),flush=True)
