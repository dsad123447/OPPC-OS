#!/bin/sh
# Debian Installer late_command, for a freshly installed target only.
set -eu
dest=/target/opt/oppc-media
mkdir -p "$dest"
mount -o bind /cdrom/oppc "$dest"
trap 'umount "$dest" || true' EXIT
if [ -f /run/oppc-profile ]; then
    cp /run/oppc-profile /target/var/lib/oppc-profile
fi
in-target /bin/sh /opt/oppc-media/target.sh
