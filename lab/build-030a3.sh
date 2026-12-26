#!/bin/sh
# Execute from a copy of the repository on Debian with armhf Rust std.
# Prerequisites: signed Alpha 2 DEB, out/a64 produced by lab/a64-build.sh.
set -eu
deb=OPPC-v0.3.0-Alpha2-armhf.deb
echo "ebc6de9da25a4da4893e67b162e0b48e8b68b5fb089e907b4c30d295da37c86e  $deb" | sha256sum -c -
tmp=$(mktemp -d)
dst="$tmp/pkg"
dpkg-deb -R "$deb" "$dst"
for file in DEBIAN/postinst usr/bin/oppc-compat usr/bin/oppc-report usr/bin/lad-settings usr/bin/oppc-welcome usr/lib/lad/lan.py usr/lib/lad/visual.py usr/lib/lad/storage.py usr/lib/lad/update_window.py; do
    test -f "$dst/$file"
    cp "source/desktop/$file" "$dst/$file"
done
sed -i 's/^Version:.*/Version: 2.6-6~alpha3/;s/^X-OPPC-Release:.*/X-OPPC-Release: v0.3.0 Alpha 3/' "$dst/DEBIAN/control"
rustc --edition 2021 --target armv7-unknown-linux-gnueabihf \
  -C linker=arm-linux-gnueabihf-gcc --crate-type cdylib -C opt-level=s -C strip=symbols \
  ${ARM_SYSROOT:+--sysroot "$ARM_SYSROOT"} source/rust/files.rs -o "$dst/usr/lib/lad/files-rs.so"
install -m755 out/a64/oppc-a64 "$dst/usr/bin/oppc-a64"
example="$dst/usr/share/lad/a64"
install -d "$example"
install -m644 out/a64/hello-a64.elf out/a64/fib.elf out/a64/libpixels.so out/a64/window.elf "$example/"
install -m755 lab/a64-view.py "$example/"
ln -s /usr/bin/oppc-a64 "$example/oppc-a64"
pkg=OPPC-v0.3.0-Alpha3-armhf.deb
SOURCE_DATE_EPOCH=0 dpkg-deb -Zgzip -z9 --root-owner-group -b "$dst" "$pkg"
dpkg-deb -R "$pkg" "$tmp/check"
diff --no-dereference -qr "$tmp/check" "$dst"
sha256sum "$pkg"
