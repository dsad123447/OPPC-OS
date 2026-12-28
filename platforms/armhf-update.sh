#!/bin/bash
# Keep the signed Alpha 6 armhf base's native components. Copy only portable code and art.
set -euo pipefail
base=OPPC-v0.3.0-Alpha6-armhf.deb
out=OPPC-v0.3.2-Dev1-armhf.deb
pc=OPPC-v0.3.2-Dev1-amd64.deb
test ! -e "$out"
echo "56a644edd145397d650da85d3c92b0c773a482a13350c22ab94e39756fea804e  $base" | sha256sum -c -
test "$(dpkg-deb -f "$pc" Architecture)" = amd64
test "$(dpkg-deb -f "$pc" Package)" = lad-desktop
test "$(dpkg-deb -f "$pc" Version)" = '2.6-8~dev1'
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
dpkg-deb -R "$base" "$work/arm"
dpkg-deb -R "$pc" "$work/pc"
# Mirror all portable files, retaining the board's native helpers and seat configuration.
python3 - "$work" <<'PY'
from pathlib import Path
import shutil, sys
root = Path(sys.argv[1])
def elf(p):
    with p.open('rb') as f:
        return f.read(4) == b'\x7fELF'
for src in (root/'pc/usr').rglob('*'):
    dst = root/'arm'/src.relative_to(root/'pc')
    if src.is_symlink() or dst.is_symlink():
        raise SystemExit(f'Unexpected symlink {src}')
    if src.is_dir():
        continue
    if elf(src) or (dst.exists() and elf(dst)):
        raise SystemExit(f'Native file in portable overlay {src}')
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        shutil.copyfile(src, dst)  # Keep the board's existing mode for each path.
    else:
        shutil.copy2(src, dst)
PY
sed -i 's/^Version:.*/Version: 2.6-8~dev1/;s/^X-OPPC-Release:.*/X-OPPC-Release: v0.3.2 Dev 1/' "$work/arm/DEBIAN/control"
cp -p "$work/pc/DEBIAN/postinst" "$work/arm/DEBIAN/postinst"
SOURCE_DATE_EPOCH=0 dpkg-deb -Zgzip -z9 --root-owner-group -b "$work/arm" "$work/out.deb"
dpkg-deb -R "$work/out.deb" "$work/check"
diff --no-dereference -qr "$work/check" "$work/arm"
test "$(dpkg-deb -f "$work/out.deb" Architecture)" = armhf
mv "$work/out.deb" "$out"
sha256sum "$out"
