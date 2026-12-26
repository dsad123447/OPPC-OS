#!/bin/sh
# OPPC OS 0.2.9 Dev 3 -> 0.3.0 Alpha 1. Run from the unpacked update directory.
set -eu
cd "$(dirname "$0")"
exec /usr/bin/python3 -I - "$@" <<'PY'
from pathlib import Path
import base64, hashlib, subprocess, sys
sys.path.insert(0,"/usr/lib/lad")
import github_updates
raw=Path("OPPC-armhf.json").read_bytes()
m=github_updates.verify(raw)
if m["tag"]!="v0.3.0-alpha1" or m["version"]!="2.6-6~alpha1":
    sys.exit("Unexpected OPPC release")
path=Path(m["file"]).absolute()
with path.open("rb") as f:
    digest=hashlib.file_digest(f,"sha256").hexdigest()
if path.stat().st_size!=m["size"] or digest!=m["sha256"]:
    sys.exit("SHA-256 mismatch")
print("OPPC OS v0.3.0 Alpha 1 · SHA-256 OK",digest,flush=True)
if sys.argv[1:]==["--verify"]:sys.exit(0)
if sys.argv[1:] or subprocess.check_output(["dpkg","--print-architecture"]).strip()!=b"armhf":
    sys.exit("OPPC armhf only")
sys.exit(subprocess.call(["/usr/bin/oppc-admin","github-update",str(path),digest,base64.b64encode(raw).decode()]))
PY
