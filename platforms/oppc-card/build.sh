#!/bin/bash
set -euo pipefail
out=$(realpath -m "${1:?output .deb}")
base=$(cd "$(dirname "$0")" && pwd)
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
units="$root/usr/lib/systemd/system"
wants="$root/etc/systemd/system/multi-user.target.wants"
mkdir -p "$wants" "$units/lad-resize.service.d" "$root/DEBIAN"
cat > "$root/DEBIAN/control" <<'EOF'
Package: oppc-card-grow
Version: 0.3.2-1
Architecture: armhf
Maintainer: OPPC Desktop <maintainer@localhost>
Section: admin
Priority: optional
Depends: lad-desktop, python3, e2fsprogs, fdisk, util-linux
Description: Expand the stock OPPC microSD root on the next boot
 For the single-partition Orange Pi PC OPPC image only.
 Back up the card first. The first boot modifies the root partition.
EOF
install -Dm644 "$base/grow.py" "$root/usr/lib/oppc-card/grow.py"
install -m644 "$base/oppc-card-grow.service" "$units/"
ln -s /usr/lib/systemd/system/oppc-card-grow.service "$wants/oppc-card-grow.service"
# Never let the legacy timer use its second, unverified partition writer.
printf '%s\n' '[Unit]' 'ConditionPathExists=!/usr/lib/oppc-card/grow.py' > "$units/lad-resize.service.d/oppc-card.conf"
chmod 0755 "$root"
SOURCE_DATE_EPOCH=0 dpkg-deb --root-owner-group -Zgzip -z9 --build "$root" "$out"
sha256sum "$out"
