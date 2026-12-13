"""Create a Debian binary package, preserving Unix owners and executable modes on Windows."""
from pathlib import Path
import gzip, io, sys, tarfile
ROOT=Path(__file__).resolve().parents[1]/"desktop"

def archive(control):
    (ROOT/"usr/share/lad/updates").mkdir(exist_ok=True)
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w",format=tarfile.GNU_FORMAT) as t:
        for path in sorted(ROOT.rglob("*")):
            if "__pycache__" in path.parts or path.parent.name=="updates":continue
            rel=path.relative_to(ROOT)
            if (rel.parts[0]=="DEBIAN")!=control or rel.as_posix()=="DEBIAN":continue
            name="./"+(path.name if control else rel.as_posix())
            item=tarfile.TarInfo(name)
            if path.is_dir():
                item.type=tarfile.DIRTYPE
                item.mode=0o755
                t.addfile(item)
                continue
            data=path.read_bytes()
            if control and path.name=="control":
                data=data.replace(b"\r\n",b"\n").rstrip(b"\n")+b"\n"
            item.mode=0o755 if data.startswith(b"#!") else 0o644
            item.size=len(data)
            t.addfile(item,io.BytesIO(data))
    return gzip.compress(buf.getvalue(),compresslevel=9,mtime=0)

def build(dest):
    with Path(dest).open("wb") as f:
        f.write(b"!<arch>\n")
        for name,data in [("debian-binary",b"2.0\n"),("control.tar.gz",archive(True)),("data.tar.gz",archive(False))]:
            f.write(f"{name+'/':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}`\n".encode("ascii"))
            f.write(data)
            if len(data)%2:f.write(b"\n")
if __name__=="__main__":build(sys.argv[1])
