#!/bin/bash
# Build the same test ramdisk for both kernels. Only Meridian loads the modules.
set -euo pipefail
root=$(realpath "${1:?Meridian SD build directory}")
out=$(realpath -m "${2:?new test ramdisk}")
test ! -e "$out"
release=$(cat "$root/boot/version")
test "$release" = 6.18.66-oppc-meridian-sd
tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/init" "$tmp/load.list"; rmdir -- "$tmp"' EXIT
arm-linux-gnueabihf-gcc -Os -Wall -Wextra -Werror -static -s "$(dirname "$0")/memory-probe.c" -o "$tmp/init"
for module in nfsv3 nfsv4; do
    /usr/sbin/modprobe --show-depends -d "$root" -S "$release" "$module"
done | awk -v prefix="$root/" '$1=="insmod" && index($2,prefix)==1 && !seen[$2]++ {print substr($2,length(prefix)+1)}' > "$tmp/load.list"
grep -q '/nfsv3.ko$' "$tmp/load.list"
grep -q '/nfsv4.ko$' "$tmp/load.list"
(
    cd "$tmp"
    printf 'init\nload.list\n' | cpio --quiet -o -H newc --owner=0:0
    cd "$root"
    {
        find "lib" -type d -print
        cat "$tmp/load.list"
    } | cpio --quiet -o -H newc --owner=0:0
) | gzip -n > "$out"
