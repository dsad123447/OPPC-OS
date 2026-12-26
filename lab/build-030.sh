#!/bin/sh
# Run from a disposable build directory with dev3.deb and before/ (v0.2.9-dev3).
set -eu
export LC_ALL=C
current=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
echo '492ee2a373ce9ce525c995f2ee179ec1f31c70477b5c19305101f0d35319e9aa  dev3.deb' | sha256sum -c -
new=OPPC-v0.3.0-Alpha1-armhf.deb
root=$(mktemp -d)
dst="$root/package"
dpkg-deb -R dev3.deb "$dst"
test "$(dpkg-deb -f dev3.deb Version)" = '2.6-5~dev3'
test "$(dpkg-deb -f dev3.deb Architecture)" = armhf
for item in DEBIAN/postinst usr/bin/lad-session usr/bin/lad-settings usr/bin/lad-start usr/bin/oppc-deb usr/bin/oppc-greeter usr/bin/oppc-home usr/bin/oppc-report usr/bin/oppc-run usr/bin/oppc-store usr/bin/oppc-tasks usr/bin/oppc-updates usr/bin/oppc-welcome usr/lib/lad/desktop_tools.py usr/lib/lad/lan.py usr/lib/lad/plugins.py usr/lib/lad/regions.py usr/lib/lad/visual.py; do
    cmp "before/source/desktop/$item" "$dst/$item"
    cp "$current/source/desktop/$item" "$dst/$item"
done
install -m644 "$current/source/desktop/usr/lib/lad/package_check.py" "$dst/usr/lib/lad/"
rustc --edition 2021 --target armv7-unknown-linux-gnueabihf \
    -C linker=arm-linux-gnueabihf-gcc -C opt-level=s -C strip=symbols \
    ${RUST_SYSROOT:+--sysroot "$RUST_SYSROOT"} "$current/source/rust/downloads.rs" -o "$dst/usr/lib/lad/downloads-rs"
sed -i 's/^Version: 2.6-5~dev3$/Version: 2.6-6~alpha1/; s/^X-OPPC-Release:.*/X-OPPC-Release: v0.3.0 Alpha 1/;s/, xfce4-taskmanager,/,/' "$dst/DEBIAN/control"
if test -f "$dst/DEBIAN/md5sums"; then
    (cd "$dst" && find . -path ./DEBIAN -prune -o -type f -print0 | sort -z | xargs -0 md5sum >DEBIAN/md5sums)
fi
sh -n "$dst/DEBIAN/postinst"
sh -n "$dst/usr/bin/lad-session"
SOURCE_DATE_EPOCH=0 dpkg-deb -Zgzip -z9 --root-owner-group -b "$dst" "$new"
test "$(dpkg-deb -f "$new" Architecture)" = armhf
test "$(dpkg-deb -f "$new" Version)" = '2.6-6~alpha1'
dpkg --compare-versions '2.6-6~alpha1' gt '2.6-5~dev3'
dpkg-deb -R "$new" "$root/verify"
diff -qr "$root/verify" "$dst"
sha256sum "$new"
