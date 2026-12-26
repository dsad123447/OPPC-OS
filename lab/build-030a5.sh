#!/bin/bash
set -eu
deb=OPPC-v0.3.0-Alpha4-armhf.deb
echo "7c6ca1080579ce18265493266a96d6a56680e4369a5cc2d6a37e2bdd1354aa85  $deb" | sha256sum -c -
tmp=$(mktemp -d)
dst="$tmp/pkg"
dpkg-deb -R "$deb" "$dst"
for file in DEBIAN/postinst usr/bin/lad-action usr/bin/lad-start usr/bin/lad-settings usr/bin/lad-start usr/bin/oppc-home usr/bin/oppc-link usr/bin/oppc-report usr/bin/oppc-store usr/bin/oppc-updates usr/bin/oppc-welcome usr/lib/lad/desktop_tools.py usr/lib/lad/lan.py usr/lib/lad/session-desktop usr/lib/lad/store.py usr/lib/lad/update_window.py usr/lib/lad/visual.py usr/share/applications/oppc-compat.desktop usr/share/lad/start.css; do
    test -f "$dst/$file"
    cp "source/desktop/$file" "$dst/$file"
done
sed -i 's/^Version:.*/Version: 2.6-6~alpha5/;s/^X-OPPC-Release:.*/X-OPPC-Release: v0.3.0 Alpha 5/' "$dst/DEBIAN/control"
install -m755 source/desktop/usr/bin/oppc-game "$dst/usr/bin/"
install -m644 source/desktop/usr/share/applications/oppc-{freedoom,dsda-doom}.desktop "$dst/usr/share/applications/"
pkg=OPPC-v0.3.0-Alpha5-armhf.deb
SOURCE_DATE_EPOCH=0 dpkg-deb -Zgzip -z9 --root-owner-group -b "$dst" "$pkg"
dpkg-deb -R "$pkg" "$tmp/check"
diff --no-dereference -qr "$tmp/check" "$dst"
sha256sum "$pkg"
