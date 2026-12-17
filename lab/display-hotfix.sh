#!/bin/sh
# Apply to an offline OPPC 0.2.7 Alpha Orange Pi PC root filesystem.
set -eu
r=${1:?mounted OPPC root required}
[ "$r" != / ] && grep -q 'OPPC OS v0.2.7' "$r/etc/issue" || exit 1
cd "$r"
install -d etc/systemd/system/lightdm.service.d usr/local/sbin
cat > etc/systemd/system/lightdm.service.d/95-oppc.conf <<'EOF'
[Unit]
StartLimitIntervalSec=120
StartLimitBurst=4
[Service]
RestartSec=5s
ExecStartPre=/usr/local/sbin/oppc-display-ready
EOF
cat > usr/local/sbin/oppc-display-ready <<'EOF'
#!/bin/sh
set -eu
if [ -e /run/oppc-display-started ]; then
    touch /run/oppc-display-safe
fi
touch /run/oppc-display-started
i=0
while [ "$i" -lt 12 ]; do
    for p in /sys/class/drm/card*-HDMI-*/status; do
        if [ -r "$p" ] && grep -qx connected "$p"; then exit 0; fi
    done
    sleep 1
    i=$((i+1))
done
exit 0
EOF
cat > usr/local/sbin/oppc-xserver <<'EOF'
#!/bin/sh
if [ -f /run/oppc-display-safe ]; then
    exec /usr/bin/X -config /etc/X11/oppc-safe.conf "$@"
fi
exec /usr/bin/X "$@"
EOF
chmod 755 usr/local/sbin/oppc-display-ready usr/local/sbin/oppc-xserver
cat > etc/X11/oppc-safe.conf <<'EOF'
Section "Device"
    Identifier "OPPC recovery"
    Driver "modesetting"
    Option "AccelMethod" "none"
    Option "SWcursor" "true"
EndSection
EOF
cat > etc/lightdm/lightdm.conf.d/94-oppc-display.conf <<'EOF'
[Seat:*]
xserver-command=/usr/local/sbin/oppc-xserver
greeter-session=oppc-recovery
EOF
cat > usr/share/xgreeters/oppc-recovery.desktop <<'EOF'
[Desktop Entry]
Name=OPPC
Type=Application
Exec=/usr/local/bin/oppc-login
EOF
install -d usr/local/bin
cat > usr/local/bin/oppc-login <<'EOF'
#!/bin/sh
if [ ! -f /run/oppc-display-safe ]; then
    exec /usr/bin/oppc-greeter
fi
exec /usr/sbin/lightdm-gtk-greeter
EOF
chmod 755 usr/local/bin/oppc-login
# Keep network daemons active. Do not gate the desktop on DHCP.
for unit in systemd-networkd-wait-online NetworkManager-wait-online; do
    ln -sfn /dev/null "etc/systemd/system/$unit.service"
done
# The GUI enrollment service owns provisioning on this image.
unlink etc/systemd/system/multi-user.target.wants/lad-local-owner.service
