#!/usr/bin/env python3
"""Build a target-specific OPPC desktop and optionally remaster pinned Debian netinst."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO/"source/build"))
sys.dont_write_bytecode = True
import package as deb

PROFILES = json.loads((HERE/"profiles.json").read_text())
LABEL = "OPPC OS 0.3.2 Dev 5"
PREFIX = "OPPC-v0.3.2-Dev5"
DISPLAY = "v0.3.2 Dev 5"
VERSION = "2.6-8~dev5"


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise ValueError(f"{path}: missing {old!r}")
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


def desktop(arch, dest, tmp):
    stage = tmp/"desktop"
    shutil.copytree(REPO/"source/desktop", stage,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*~"))
    # LightDM seat defaults belong to a new installation, never an existing PC.
    for name in ("60-lad.conf", "75-oppc.conf"):
        (stage/"etc/lightdm/lightdm.conf.d"/name).unlink()
    control = stage/"DEBIAN/control"
    edit(control, "Architecture: all", "Architecture: "+arch)
    edit(control, "2.6-6~alpha6", VERSION)
    edit(control, "v0.3.0 Alpha 6", DISPLAY)
    edit(stage/"DEBIAN/postinst", "v0.3.0 Alpha 6", DISPLAY)
    edit(control, "ARM and x86-64", "ARM and x86")
    # Keep the optional GPIO panel functional where libgpiod v2 is available.
    edit(control, "python3-libgpiod (>= 2), ",
         "python3-libgpiod (>= 2), " if arch == "arm64" else "")
    edit(control, "Depends: ca-certificates,", "Depends: xserver-xorg, xserver-xorg-video-all, xcape, gir1.2-vte-2.91, ca-certificates,")
    edit(control, "Recommends: gir1.2-vte-2.91, xcape, ", "Recommends: ")
    usr = stage/"usr"
    for name in ("lad-settings", "oppc-report", "oppc-welcome"):
        edit(usr/"bin"/name, "v0.3.0 Alpha 6", DISPLAY)
    edit(usr/"lib/lad/visual.py", "v0.3.0 Alpha 6", DISPLAY)
    edit(usr/"lib/lad/lan.py", 'return {"2.6-6~alpha6"',
         'return {' + json.dumps(VERSION) + ':' + json.dumps(DISPLAY) + ',"2.6-8~dev4":"v0.3.2 Dev 4","2.6-8~dev3":"v0.3.2 Dev 3","2.6-8~dev2":"v0.3.2 Dev 2","2.6-8~dev1":"v0.3.2 Dev 1","2.6-7~dev2":"v0.3.1 Dev 2","2.6-7~dev1":"v0.3.1 Dev 1","2.6-6~alpha6"')
    edit(usr/"bin/oppc-backgrounds", 'names={"coast":',
         'names={"Orbi":t("Орби","Orbi","奥比"),"Deep-Space":t("Дальний космос","Deep Space","深空"),"coast":')
    edit(usr/"bin/oppc-backgrounds", 'glob("*.svg"))', 'glob("*.svg")),*sorted((root/"backgrounds").glob("*.png"))')
    previews=usr/"share/lad/previews"
    previews.mkdir(exist_ok=True)
    for name in ("Orbi", "Deep-Space"):
        shutil.copyfile(REPO/"wallpapers"/(name+".png"), usr/"share/lad/backgrounds"/(name+".png"))
        shutil.copyfile(REPO/"wallpapers/previews"/(name+".jpg"), previews/(name+".jpg"))
    shutil.copyfile(REPO/"wallpapers/previews/Coast.jpg", previews/"coast.jpg")
    shutil.copyfile(HERE/"oppc-platform", usr/"bin/oppc-platform")
    # Use the portable implementations. No ARM binaries or H3-specific updates.
    for item in stage.rglob("*"):
        if item.is_file() and item.read_bytes().startswith(b"\x7fELF"):
            raise ValueError(f"Unexpected native object: {item}")
    deb.ROOT = stage
    deb.build(dest)


def newc(files):
    out = bytearray()
    for ino, (name, data) in enumerate([*files, ("TRAILER!!!", b"")], 1):
        raw = name.encode()+b"\0"
        fields = [ino,0o100644,0,0,1,0,len(data),0,0,0,0,len(raw),0]
        out.extend(b"070701"+"".join(f"{n:08x}" for n in fields).encode()+raw)
        out.extend(b"\0"*(-len(out)%4))
        out.extend(data)
        out.extend(b"\0"*(-len(out)%4))
    return gzip.compress(bytes(out), mtime=0)


def remaster(arch, base, pkg, target, tmp):
    profile = PROFILES[arch]
    if sha256(base) != profile["sha256"]:
        raise ValueError("This is not the pinned "+arch+" Debian image")
    def xor(*args):
        tool = os.environ.get("XORRISO", "xorriso")
        args = [Path(os.path.relpath(a)).as_posix() if isinstance(a,Path) else a for a in args]
        subprocess.run([tool, "-abort_on", "FAILURE", *args], check=True)

    menus = {"boot/grub/grub.cfg": [("'Graphical install'", "'Graphical install - "+LABEL+"'"),
                                    ("'Install'", "'Install - "+LABEL+"'")]}
    if arch != "arm64":
        menus["isolinux/menu.cfg"] = [("Debian GNU/Linux installer menu",LABEL+" / Debian")]
        menus["isolinux/gtk.cfg"] = [("^Graphical install","^Graphical install - OPPC OS")]
        menus["isolinux/txt.cfg"] = [("^Install","^Install - OPPC OS")]
    initrds = [profile["dir"]+"/"+f for f in ("initrd.gz","gtk/initrd.gz")]
    paths = {f:tmp/f.replace("/","-") for f in [*menus,*initrds,"md5sum.txt"]}
    xor("-osirrox","on","-indev",base,*[v for f,p in paths.items() for v in ("-extract","/"+f,p)])
    for p in paths.values():
        p.chmod(0o600)
    for name, changes in menus.items():
        for old,new in changes:
            edit(paths[name],old,new)
    seed = (HERE/"preseed.cfg").read_bytes().replace(b"\r\n",b"\n")
    if any(key in seed for key in (b"partman", b"grub-installer/bootdev", b"user-password")):
        raise ValueError("Unattended disk selection or credentials are not allowed")
    addition = newc([("preseed.cfg",seed)])
    for name in initrds:
        with paths[name].open("ab") as stream:
            stream.write(addition)
    paths["oppc/desktop.deb"] = pkg
    paths["oppc/60-oppc.conf"] = HERE/"60-oppc.conf"
    paths["oppc/README.txt"] = HERE/"media.txt"
    md = paths["md5sum.txt"]
    sums = {}
    for line in md.read_text().splitlines():
        digest,name = line.split(maxsplit=1)
        sums[name.removeprefix("./")] = digest
    for name, path in paths.items():
        if name != "md5sum.txt":
            sums[name] = hashlib.md5(path.read_bytes(),usedforsecurity=False).hexdigest()
    md.write_bytes("".join(f"{v}  ./{k}\n" for k,v in sums.items()).encode())
    xor("-indev",base,"-outdev",target,"-boot_image","any","replay",
        *[v for f,p in paths.items() for v in ("-map",p,"/"+f)],"-commit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arch",choices=PROFILES)
    parser.add_argument("out",type=Path)
    parser.add_argument("--iso",type=Path,help="Pinned, unmodified Debian netinst")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    name = PREFIX+"-"+args.arch
    pkg = args.out/(name+".deb")
    image = args.out/(name+"-netinst.iso")
    if pkg.exists() or (args.iso and image.exists()):
        raise FileExistsError("Use a fresh output directory")
    with tempfile.TemporaryDirectory(dir=args.out) as folder:
        tmp = Path(folder)
        desktop(args.arch, tmp/pkg.name, tmp)
        files = [pkg]
        if args.iso:
            remaster(args.arch, args.iso, tmp/pkg.name, tmp/image.name, tmp)
            files.append(image)
        for f in files:
            (tmp/f.name).rename(f)
            print(sha256(f), f.name)


if __name__ == "__main__":
    main()
