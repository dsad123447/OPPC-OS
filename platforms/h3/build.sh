#!/bin/bash
# Linux 6.18.66, clean source tree or the matching OPPC build cache, not a live /boot.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?Linux 6.18.66 source tree}")
dest=$(realpath -m "${2:?new output directory}")
export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- KBUILD_BUILD_USER=oppc KBUILD_BUILD_HOST=builder
cd "$src"
test "$(make -s kernelversion)" = 6.18.66
test ! -e "$dest"
case "${OPPC_KERNEL:-dev1}" in
    dev1) suffix=-oppc031-sunxi ;;
    dev2) suffix=-oppc031d2-sunxi ;;
    dev032) suffix=-oppc032d1-sunxi ;;
    meridian-sd) suffix=-oppc-meridian-sd ;;
    *) echo "Expected OPPC_KERNEL=dev1, dev2, dev032 or meridian-sd" >&2; exit 2 ;;
esac
original=0192273d22900277d2b6308d527b10c33ca92eba321e368eed5d2dbc7e9a9f3d
balanced=af9b56f3cd96db2c16b920bacc0d68cfc5dc14a73bcfe68f1d614d9e31d00e27
responsive=c0293b1da4ced73e60b8817dd2212b2876dac1426f7672ac141d0d3f86594b96
if test -f .config; then cmp .config "$here/sunxi.config"; fi
# Verify identical source on Windows and Linux regardless of git line endings.
current=$(sed 's/\r$//' kernel/sched/fair.c | sha256sum | cut -d' ' -f1)
if [[ "$suffix:$current" = "-oppc032d1-sunxi:$responsive" ||
      "$suffix:$current" = "-oppc-meridian-sd:$responsive" ||
      "$suffix:$current" = "-oppc031d2-sunxi:$balanced" ]]; then
    echo "Verified pre-applied scheduler for $suffix"
else
    echo "$original  kernel/sched/fair.c" | sha256sum -c -
    patch --batch --fuzz=0 -p1 < "$here/../../lab/kernel/0001-oppc-sched.patch"
    if test "$suffix" != -oppc031-sunxi; then
        patch --batch --fuzz=0 -p1 < "$here/../../lab/kernel/0002-oppc-balanced.patch"
        echo "$balanced  kernel/sched/fair.c" | sha256sum -c -
    fi
    if [[ "$suffix" = -oppc032d1-sunxi || "$suffix" = -oppc-meridian-sd ]]; then
        patch --batch --fuzz=0 -p1 < "$here/../../lab/kernel/0003-oppc-responsive.patch"
        echo "$responsive  kernel/sched/fair.c" | sha256sum -c -
    fi
fi
if test ! -f .config; then cp "$here/sunxi.config" .config; fi
scripts/config --set-str LOCALVERSION "$suffix" -d LOCALVERSION_AUTO
if [[ "$suffix" = -oppc-meridian-sd ]]; then
    # Local root only. Keep the NFS client available after mounting microSD.
    scripts/config -d ROOT_NFS -m NFS_FS -m NFS_V3 -m NFS_V4
fi
make olddefconfig
if [[ "$suffix" = -oppc-meridian-sd ]]; then
    for opt in NFS_FS NFS_V3 NFS_V4; do
        grep -qx "CONFIG_${opt}=m" .config || { echo "Expected module $opt"; exit 1; }
    done
    for opt in NO_HZ_IDLE ZRAM ZRAM_DEF_COMP_LZ4 USB_OHCI_HCD USB_HID HID_GENERIC DRM_SUN4I FRAMEBUFFER_CONSOLE SND_SUN4I_CODEC; do
        grep -qx "CONFIG_${opt}=y" .config || { echo "Missing $opt"; exit 1; }
    done
fi
for opt in SERIAL_8250_CONSOLE MMC_SUNXI DRM_LIMA DRM_SUN4I_HDMI USB_EHCI_HCD DWMAC_SUN8I EXT4_FS INPUT_EVDEV SUN8I_THERMAL BLK_DEV_INITRD; do
    grep -qx "CONFIG_${opt}=y" .config || { echo "Missing $opt"; exit 1; }
done
dtbs=(allwinner/sun8i-h3-{orangepi-pc,orangepi-pc-plus,orangepi-one,bananapi-m2-plus}.dtb)
make -j"${JOBS:-3}" zImage "${dtbs[@]}" modules
release=$(make -s kernelrelease)
test "$release" = "6.18.66$suffix"
mkdir -p "$dest/boot"
cp arch/arm/boot/zImage "$dest/boot/"
cp .config "$dest/boot/config"
for dtb in "${dtbs[@]}"; do cp "arch/arm/boot/dts/$dtb" "$dest/boot/"; done
make INSTALL_MOD_PATH="$dest" modules_install
echo "$release" > "$dest/boot/version"
echo "OPPC_BUILD_OK $release"
