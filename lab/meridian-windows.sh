#!/bin/bash
set -eu
export HOME=$(mktemp -d)
export XDG_RUNTIME_DIR="$HOME/runtime" XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache"
export NO_AT_BRIDGE=1 GTK_THEME=Adwaita:dark XDG_CURRENT_DESKTOP=OPPC LANGUAGE=ru LC_ALL=C.UTF-8
mkdir -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME/lad" "$HOME/Desktop"
chmod 700 "$XDG_RUNTIME_DIR"
echo ru > "$XDG_CONFIG_HOME/lad/language"
/usr/lib/lad/openbox-config "$HOME/rc.xml"
openbox --config-file "$HOME/rc.xml" &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
LANG=ru_RU.UTF-8 /usr/lib/lad/session-desktop
oppc-widgets --desktop &
timeout 45 xdotool search --onlyvisible --sync --name "OPPC · " >/dev/null
sleep 4
OPPC_XVFB_BENCH=1 python3 -B lab/meridian-windows.py 4 "$@"
free -h
