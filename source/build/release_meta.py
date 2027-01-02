"""Generate signed-update metadata for an OPPC-produced DEB."""
import email.parser
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

path = Path(sys.argv[1])
if not re.fullmatch(r"OPPC-[a-zA-Z0-9.+~-]{1,100}-(armhf|amd64)\.deb", path.name):
    raise ValueError("Expected OPPC DEB")
if not 0 < path.stat().st_size <= 64 * 2**20:
    raise ValueError("Bad size")
with path.open("rb") as f:
    if f.read(8) != b'!<arch>\n':
        raise ValueError("Not a DEB")
    for name in (b"debian-binary", b"control.tar.gz", b"data.tar.gz"):
        header = f.read(60)
        if len(header) != 60 or header[:16].strip().rstrip(b"/") != name:
            raise ValueError("Unexpected OPPC archive")
        size = int(header[48:58])
        if not 0 < size <= 64 * 2**20:
            raise ValueError("Unexpected member size")
        data = f.read(size)
        if len(data) != size:
            raise ValueError("Truncated data")
        if size % 2:
            f.read(1)
        if name == b"control.tar.gz":
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as control:
                fields = email.parser.BytesParser().parsebytes(control.extractfile("./control").read(65536))
    if f.read(1):
        raise ValueError("Trailing data")
    if fields["Package"] != "lad-desktop" or fields["Architecture"] != path.stem.rsplit("-",1)[1]:
        raise ValueError("Unexpected OPPC package")
    if not re.fullmatch(r"[0-9][0-9a-zA-Z.+~:-]{1,63}", fields["Version"]):
        raise ValueError("Bad version")
    f.seek(0)
    print(json.dumps(dict(architecture=fields["Architecture"],version=fields["Version"], sha256=hashlib.file_digest(f, "sha256").hexdigest(),
                          size=path.stat().st_size, file=path.name)))
