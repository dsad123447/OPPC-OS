# OPPC scheduler experiment · Linux 6.18.66

The patch adds an opt-in kernel command line parameter. With no parameter or `oppc_sched=stock` the base slice stays at 700 µs before CPU scaling. With `oppc_sched=desktop` it starts at 500 µs. The normal Linux EEVDF policy and CPU scaling remain in place. This is not a BORE port. A smaller slice may increase context switches and power use.

Apply from the matching Linux source tree. The original kernel/sched/fair.c SHA-256 is `0192273d22900277d2b6308d527b10c33ca92eba321e368eed5d2dbc7e9a9f3d`.

```sh
git apply --check /path/to/0001-oppc-sched.patch
git apply /path/to/0001-oppc-sched.patch
export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf-
make sunxi_defconfig
make -j2 zImage allwinner/sun8i-h3-orangepi-pc.dtb
```

The lab build used an existing H3 configuration. The ARM object, zImage and DTB compiled. Boot, drivers, temperature, latency and throughput still need an A/B test on a spare card with matching modules and initramfs. The desktop update does not install these files.
