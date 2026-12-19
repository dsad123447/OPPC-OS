"""Exercise the packaged apply-update script without privileges or APT changes."""
import base64
from pathlib import Path
from unittest.mock import patch
import os
import runpy
import sys
import subprocess as sp

root,deb,manifest=map(Path,sys.argv[1:4])
lib=root/"usr/lib/lad"
sys.path.insert(0,str(lib))
from github_updates import verify
raw=manifest.read_bytes()
meta=verify(raw)
actual_read=sp.check_output
calls=[]
version="2.6-4~preview1"

def get(args,**kw):
    if args[0]=="dpkg-query":
        return "install ok installed" if "Status" in args[2] else version
    if args[0]=="dpkg":
        return "armhf"
    return actual_read(args,**kw)

original_run=sp.run
def run(args,**kw):
    global version
    if args[0]=="/usr/sbin/runuser":
        kw["stdout"].write(Path(args[-1]).read_bytes())
        return
    if args[0]=="apt":
        assert args[1:4]==["--no-remove","--no-install-recommends","install"]
        assert Path(args[-1]).read_bytes()==deb.read_bytes()
        calls.append(1)
        version=meta["version"]
        return
    if args[0] not in ("dpkg","dpkg-deb","/usr/bin/openssl"):
        raise AssertionError(args[0])
    return original_run(args,**kw)

def start(digest):
    sys.argv=["apply-update",str(deb),digest,base64.b64encode(raw).decode(),"github"]
    runpy.run_path(str(lib/"apply-update"))

with patch.dict(os.environ,{"SUDO_USER":"fixture"}),patch.object(sp,"check_output",get),patch.object(sp,"run",run):
    try:start("a"*64)
    except SystemExit as exc:assert str(exc)=="Invalid signed digest"
    else:raise AssertionError("Untrusted hash accepted")
    assert not calls
    start(meta["sha256"])
    assert calls==[1]
    try:start(meta["sha256"])
    except sp.CalledProcessError as e:assert e.cmd[:2]==["dpkg","--compare-versions"]
    else:raise AssertionError("Duplicate package accepted")
    assert calls==[1]
print("APPLY SIGNATURE + STAGING + VERSION OK (APT stub)")
