"""Verify local candidate packages against 0.3.1 Dev 2, without installation."""
from pathlib import Path
import ast, io, sys, tarfile, hashlib

def unpack(deb):
    files={}
    with deb.open("rb") as f:
        assert f.read(8)==b"!<arch>\n"
        for section in ("debian-binary","control.tar","data.tar"):
            head=f.read(60)
            assert head[:16].decode().startswith(section) and head[-2:]==b"\x60\n"
            size=int(head[48:58])
            data=f.read(size)
            assert len(data)==size
            f.read(size%2)
            if section=="debian-binary":
                assert data==b"2.0\n"
                continue
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as t:
                for m in t:
                    if m.isdir():continue
                    path=("DEBIAN/" if section=="control.tar" else "")+m.name.removeprefix("./")
                    assert not path.startswith(("/", "boot/","lib/modules/","usr/lib/modules/"))
                    assert ".." not in path.split("/") and path not in files
                    assert m.isfile() or m.issym()
                    assert m.uid==m.gid==0
                    files[path]=(m.mode,m.linkname,t.extractfile(m).read() if m.isfile() else b"")
        assert not f.read(1)
    return files

if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3:
        sys.exit("python3 lab/verify-dev2.py DIR_PREVIOUS DIR_CANDIDATE")
    before,after=map(Path,sys.argv[1:])
    for arch in ("amd64","arm64","i386","armhf"):
        old=unpack(before/f"OPPC-v0.3.1-Dev2-{arch}.deb")
        pkg=after/f"OPPC-v0.3.2-Dev1-{arch}.deb"
        assert pkg.stat().st_size<=64*1024*1024
        new=unpack(pkg)
        if arch=="amd64":portable=new
        assert old.keys()==new.keys(),(old.keys()-new.keys(),new.keys()-old.keys())
        meta=new["DEBIAN/control"][2].decode().splitlines()
        for line in ("Package: lad-desktop","Version: 2.6-8~dev1",
                     "X-OPPC-Release: v0.3.2 Dev 1","Architecture: "+arch):
            assert line in meta,line
        assert b"v0.3.2 Dev 1" in new["DEBIAN/postinst"][2]
        native=changed=0
        for path,(mode,link,data) in new.items():
            assert (mode,link)==old[path][:2],path
            if link:
                assert link.lstrip("/") in new,link
            if path.startswith("usr/") and path in portable:
                assert data==portable[path][2],path
            if data.startswith(b"\x7fELF") or old[path][2].startswith(b"\x7fELF"):
                assert arch=="armhf" and new[path]==old[path],path
                native+=1
            if path.startswith("etc/lightdm/"):assert old[path]==new[path],path
            if path.startswith("usr/bin/") or path=="DEBIAN/postinst":assert mode==0o755,path
            if data.startswith(b"#!/usr/bin/python3") or path.endswith(".py"):
                ast.parse(data,path,feature_version=(3,11))
            changed+=new[path]!=old[path]
        assert native==(9 if arch=="armhf" else 0)
        print(arch,"entries",len(new),"changed",changed,"preserved ELF",native,hashlib.sha256(pkg.read_bytes()).hexdigest())
    print("PACKAGE_VALIDATION_OK")
