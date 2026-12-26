"""Create the user-facing offline ZIP next to the signed release."""
import hashlib,sys,zipfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]
folder=Path(sys.argv[1])
deb=folder/"OPPC-v0.3.0-Alpha2-armhf.deb"
meta=folder/"OPPC-armhf.json"
bundle=folder/"OPPC-v0.3.0-Alpha2-Offline.zip"
with zipfile.ZipFile(bundle,"w",zipfile.ZIP_DEFLATED) as z:
    for p in (deb,meta):z.write(p,"OPPC/"+p.name)
    z.writestr("OPPC/Install.py",(src/"source/desktop/usr/lib/lad/update_window.py").read_text(encoding="utf-8").replace("\r\n","\n"))
    z.writestr("OPPC/Install.sh",'#!/bin/sh\nexec /usr/bin/python3 -I "$(dirname "$0")/Install.py"\n')
    z.writestr("OPPC/README.txt","OPPC OS 0.3.0 Alpha 2 · armhf\n0.2.9 Dev 3 / 0.3.0 Alpha 1\n\nРаспакуйте папку OPPC в домашнюю папку.\nExtract OPPC to your home directory.\n请将 OPPC 文件夹解压到主目录。\n\nWin + R\nsh -c 'python3 -I ~/OPPC/Install.py'\n")
(folder/"SHA256SUMS.txt").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in (deb,meta,bundle)),encoding="ascii",newline="\n")
