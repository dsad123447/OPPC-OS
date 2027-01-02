#!/bin/bash
# Keep the signed Dev 1 armhf base's native components. Overlay portable code and the optional armhf launcher.
set -euo pipefail
base=OPPC-v0.3.2-Dev1-armhf.deb
out=OPPC-v0.3.3-Preview1-armhf.deb
pc=OPPC-v0.3.3-Preview1-amd64.deb
test ! -e "$out"
echo "22e0e8c03625e7a784636f6658f1a1733e1e59fd765ca4730264a7dbf76dc8e3  $base" | sha256sum -c -
test "$(dpkg-deb -f "$pc" Architecture)" = amd64
test "$(dpkg-deb -f "$pc" Package)" = lad-desktop
test "$(dpkg-deb -f "$pc" Version)" = '2.6-9~preview1'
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
sed -i 's/^Version:.*/Version: 2.6-9~preview1/;s/^X-OPPC-Release:.*/X-OPPC-Release: v0.3.3 Preview 1/' "$work/arm/DEBIAN/control"
# Retain the published ARM build label for upgrade history.
sed -i 's/"2.6-8~dev5":/"2.6-8~dev5.1":"v0.3.2 Dev 5","2.6-8~dev5":/' "$work/arm/usr/lib/lad/lan.py"
grep -q '"2.6-8~dev5.1"' "$work/arm/usr/lib/lad/lan.py"
# The launcher is the only new native component. A portable fallback is included
# in source/desktop for builders without an armhf Rust toolchain.
if [[ -n ${OPPC_LAUNCH_ARMHF:-} ]]; then
    LC_ALL=C readelf -h "$OPPC_LAUNCH_ARMHF" | grep -Eq 'Machine: +ARM$'
    LC_ALL=C readelf -h "$OPPC_LAUNCH_ARMHF" | grep -q 'hard-float ABI'
    LC_ALL=C readelf -d "$OPPC_LAUNCH_ARMHF" | grep -q 'libsystemd.so.0'
    install -m755 "$OPPC_LAUNCH_ARMHF" "$work/arm/usr/bin/oppc-quick"
    sed -i '/^Depends:/ s/^Depends: /Depends: libsystemd0, /' "$work/arm/DEBIAN/control"
fi
cp -p "$work/pc/DEBIAN/postinst" "$work/arm/DEBIAN/postinst"
SOURCE_DATE_EPOCH=0 dpkg-deb -Zgzip -z9 --root-owner-group -b "$work/arm" "$work/out.deb"
dpkg-deb -R "$work/out.deb" "$work/check"
diff --no-dereference -qr "$work/check" "$work/arm"
test "$(dpkg-deb -f "$work/out.deb" Architecture)" = armhf
mv "$work/out.deb" "$out"
sha256sum "$out"
