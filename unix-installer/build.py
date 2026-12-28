"""Create native Bash installer archives for the same release as BuildPair.ps1."""
import argparse
import hashlib
import re
import stat
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
windows = root.parent / "sd-installer"
template = (root / "Install.in").read_text(encoding="utf8")

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def render(os_name, image, package, packed, raw, debhash, size, version, manifest_hash):
    values = dict(OS=os_name, IMAGE=image, DEB=package, PACKED=packed, RAW=raw,
                  DEBHASH=debhash, SIZE=size, VERSION=version, MANIFESTHASH=manifest_hash)
    return re.sub(r'@([A-Z]+)@', lambda m:str(values[m[1]]),template).encode("utf8")

def put(archive, name, data, executable=False):
    entry = zipfile.ZipInfo(name)
    entry.create_system = 3
    entry.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
    archive.writestr(entry,data)

def build(image, package, out):
    image_cs = (windows / "Image.cs").read_text(encoding="utf8")
    update_cs = (windows / "Update.cs").read_text(encoding="utf8")
    size = int(re.search(r'\bSize = (\d+)L',image_cs)[1])
    packed = re.search(r'PackedHash = "([a-f0-9]{64})"',image_cs)[1]
    raw = re.search(r'RawHash = "([a-f0-9]{64})"',image_cs)[1]
    debhash = re.search(r'Hash="([a-f0-9]{64})"',update_cs)[1]
    filename = re.search(r'FileName="(OPPC-[A-Za-z0-9.+~-]+-armhf\.deb)"',update_cs)[1]
    prefix = filename.removesuffix("-armhf.deb")
    version = prefix.removeprefix("OPPC-")
    manifest = package.with_name("OPPC-armhf.json")
    manifest_hash = re.search(r'ManifestHash="([a-f0-9]{64})"',update_cs)[1]
    if digest(manifest)!=manifest_hash or package.name!=filename:
        raise ValueError("Missing or stale signed manifest or incorrect package name")
    if size != 5*2**30 or digest(image)!=packed or digest(package)!=debhash:
        raise ValueError("Update or image does not match Windows release")
    out.mkdir(parents=True,exist_ok=True)
    img = prefix+"-OrangePi-PC.img.gz"
    for system,label,script in [("Linux","Linux","Install.sh"),("Darwin","macOS","Install.command")]:
        folder = prefix+"-"+label
        path = out/(folder+".zip")
        data = render(system,img,filename,packed,raw,debhash,size,version,manifest_hash)
        with zipfile.ZipFile(path,"x",allowZip64=True) as z:
            put(z,folder+"/"+script,data,True)
            put(z,folder+"/README.txt",(root/"README.txt").read_bytes())
            put(z,folder+"/"+filename,package.read_bytes())
            put(z,folder+"/"+manifest.name,manifest.read_bytes())
            put(z,folder+"/SHA256SUMS.txt",f"{debhash}  {filename}\n{manifest_hash}  {manifest.name}\n{packed}  {img}\n".encode("ascii"))
            z.write(image,folder+"/"+img)
        with zipfile.ZipFile(path) as z:
            assert z.getinfo(folder+"/"+script).external_attr>>16 & 0o111
            assert z.read(folder+"/"+script)==data and z.read(folder+"/"+filename)==package.read_bytes()
            assert z.read(folder+"/"+manifest.name)==manifest.read_bytes()
            with z.open(folder+"/"+img) as f:
                assert hashlib.file_digest(f,"sha256").hexdigest()==packed
        print("ARCHIVE_OK",path,flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("image","package","out"):
        parser.add_argument(arg,type=Path)
    build(**vars(parser.parse_args()))
