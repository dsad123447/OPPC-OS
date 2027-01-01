#!/bin/bash
set -euo pipefail
out=$(realpath -m "$1")
test ! -e "$out"
tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/init"; rmdir -- "$tmp"' EXIT
case "${OPPC_KERNEL:-dev2}" in
    dev2) version=6.18.66-oppc031d2-sunxi ;;
    dev032) version=6.18.66-oppc032d1-sunxi ;;
    meridian-sd) version=6.18.66-oppc-meridian-sd ;;
    *) exit 2 ;;
esac
arm-linux-gnueabihf-gcc -O2 -Wall -Wextra -Werror -static -s -DEXPECT_RELEASE="\"$version\"" "$(dirname "$0")/probe-dev2.c" -o "$tmp/init"
cd "$tmp"
printf 'init\n' | cpio -o -H newc --owner=0:0 | gzip -n > "$out"
