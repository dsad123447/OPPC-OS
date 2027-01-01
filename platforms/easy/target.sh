#!/bin/sh
# Runs inside the new target. Scope the media trust to one local repository.
set -eu
export DEBIAN_FRONTEND=noninteractive
dir=/opt/oppc-media
idx=/var/lib/apt/oppc-lists
mkdir -p "$idx/partial"
printf 'deb [trusted=yes] file:/opt/oppc-media ./\n' > /run/oppc-offline.list
offline(){
  apt-get -o Dir::Etc::sourcelist=/run/oppc-offline.list \
    -o Dir::Etc::sourceparts=- -o Dir::State::lists="$idx" \
    -o Acquire::Languages=none -o Acquire::Retries=0 \
    -o APT::Get::List-Cleanup=false "$@"
}
if [ -f "$dir/Packages.gz" ]; then
    offline update
    offline -y --no-install-recommends --no-remove install "$dir/desktop.deb"
else
    # The installer keeps its temporary optical source until finish-install.
    # This edition must resolve packages exclusively against the network mirrors.
    if [ -f /etc/apt/sources.list ]; then
        sed -i '/^[[:space:]]*deb[[:space:]]\+cdrom:/d' /etc/apt/sources.list
    fi
    apt-get -o Acquire::Retries=2 update
    apt-get -o Acquire::Retries=2 -y --no-install-recommends --no-remove install "$dir/desktop.deb"
fi
dpkg-query -W -f='${Status}\n' lad-desktop | grep -qx 'install ok installed'
mkdir -p /etc/lightdm/lightdm.conf.d
cp "$dir/60-oppc.conf" /etc/lightdm/lightdm.conf.d/
if [ -f /var/lib/oppc-profile ]; then
    { read -r locale; read -r login; read -r auto; } < /var/lib/oppc-profile
    case "$login" in ''|*[!a-z0-9]*) exit 1;; esac
    [ "$(id -u "$login")" -ge 1000 ]
    if [ "$auto" = 1 ]; then
        printf '[Seat:*]\nautologin-user=%s\nautologin-user-timeout=0\nautologin-session=lad\n' "$login" > /etc/lightdm/lightdm.conf.d/90-oppc-first.conf
    fi
    if [ "$locale" = 'ru_RU.UTF-8' ]; then
        printf 'XKBMODEL="pc105"\nXKBLAYOUT="us,ru"\nXKBVARIANT=","\nXKBOPTIONS="grp:alt_shift_toggle"\n' > /etc/default/keyboard
    fi
fi
. /etc/os-release
if ! grep -shE '^(deb |URIs:).*https?://' /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources | grep -q .; then
    case "$VERSION_CODENAME" in trixie|bookworm)
        printf 'deb https://deb.debian.org/debian %s main non-free-firmware\ndeb https://deb.debian.org/debian-security %s-security main non-free-firmware\n' "$VERSION_CODENAME" "$VERSION_CODENAME" > /etc/apt/sources.list.d/oppc-debian.list ;;
    esac
fi
systemctl set-default graphical.target
rm -f /run/oppc-offline.list /var/lib/oppc-profile
