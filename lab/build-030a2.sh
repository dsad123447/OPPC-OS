#!/bin/sh
# Run in a disposable Debian build directory with Alpha 1 saved as old.deb.
set -eu
current=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
echo 'c3630b02c208e3d0324071bac88ade04e90944c1a1eed649b4ed362e51fae150  old.deb' | sha256sum -c -
root=$(mktemp -d)
dst="$root/package"
dpkg-deb -R old.deb "$dst"
src="$current/source/desktop"
cd "$src"
# Preserve installed executable modes even when the checkout is on NTFS.
find usr etc -type f ! -path '*/__pycache__/*' ! -name '*.pyc' -print | while read -r item; do
    if test -f "$dst/$item"; then
        cp "$item" "$dst/$item"
    else
        case "$item" in
            usr/bin/oppc-terminal|usr/lib/lad/askpass) mode=755 ;;
            usr/lib/lad/update_window.py|usr/share/applications/oppc-terminal.desktop|usr/share/icons/hicolor/scalable/apps/oppc-*.svg) mode=644 ;;
            *) echo "Unexpected new file $item"; exit 1 ;;
        esac
        install -D -m "$mode" "$item" "$dst/$item"
    fi
done
cp DEBIAN/postinst "$dst/DEBIAN/postinst"
sed -i 's/^Version:.*/Version: 2.6-6~alpha2/;s/^X-OPPC-Release:.*/X-OPPC-Release: v0.3.0 Alpha 2/;s/^Recommends: xcape/Recommends: gir1.2-vte-2.91, xcape/' "$dst/DEBIAN/control"
cd - >/dev/null
rustc --edition 2021 --target armv7-unknown-linux-gnueabihf \
    -C linker=arm-linux-gnueabihf-gcc --crate-type cdylib -C opt-level=s -C strip=symbols \
    ${RUST_SYSROOT:+--sysroot "$RUST_SYSROOT"} "$current/source/rust/processes.rs" -o "$dst/usr/lib/lad/processes-rs.so"
test -x "$dst/usr/bin/oppc-terminal"
test -x "$dst/usr/lib/lad/askpass"
pkg=OPPC-v0.3.0-Alpha2-armhf.deb
SOURCE_DATE_EPOCH=0 dpkg-deb -Zgzip -z9 --root-owner-group -b "$dst" "$pkg"
dpkg-deb -R "$pkg" "$root/verify"
diff -qr "$root/verify" "$dst"
sha256sum "$pkg"
