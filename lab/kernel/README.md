# OPPC scheduler experiment · Linux 6.18.66

## 0.3.2 Dev 1 · H3 wakeup experiment

Use the Linux 6.18.66 tarball in a fresh directory, LF source files and the ARM hard-float cross compiler. The dev032 target applies patches 0001, 0002 and 0003 in order or accepts the same pre-patched fair.c after SHA-256 verification. Run from the OPPC checkout.

```sh
OPPC_KERNEL=dev032 bash platforms/h3/build.sh /path/to/linux-6.18.66 /tmp/oppc-k3
OPPC_KERNEL=dev032 bash platforms/h3/probe-dev2.sh /tmp/oppc-k3/probe.gz
python3 platforms/h3/test-dev2.py /tmp/oppc-k3 --logs /tmp/oppc-k3/logs
```

Default boot retains the stock base slice. The optional `oppc_sched=responsive` reduces the initial requested slice by 25% when a light SCHED_NORMAL user task wakes up on a contended run queue. The threshold is one quarter of SCHED_CAPACITY_SCALE. Initial placement, kernel threads, group entities, explicit custom slices and carried relative deadlines are excluded. The normal deadline update resets the slice. The most recent valid boot argument wins. Use `oppc_sched=stock` to disable the experiment.

Only the responsive profile creates `/proc/oppc_short_wakes`, the sum of per-CPU unsigned counters. It records branch executions, includes background tasks, can wrap and gives no latency information. The diskless QEMU test requires the counter to advance under load and to be absent in all other profiles. The 13 cases check CPU affinity, wakeups and clean shutdown. Physical measurements are still required for input delay, throughput, fairness, power and thermal effects. Keep this kernel separate from desktop updates.

## Dev 2 · Orange Pi PC / Allwinner H3

Use a clean Linux 6.18.66 tree. The builder checks fair.c, applies 0001 followed by 0002 and produces a separate 6.18.66-oppc031d2-sunxi image. Omitting OPPC_KERNEL selects the older Dev 1 build. The desktop DEB never installs the lab kernel.

```sh
OPPC_KERNEL=dev2 bash platforms/h3/build.sh /path/to/linux-6.18.66 /tmp/oppc-k2
bash platforms/h3/probe-dev2.sh /tmp/oppc-k2/probe.gz
python3 platforms/h3/test-dev2.py /tmp/oppc-k2 --logs /tmp/oppc-k2/logs
```

In the normal logarithmic scaling mode the new opt-in `oppc_sched=balanced` caps the CPU multiplier at two. It keeps 700 µs on one online CPU and gives 1400 µs on two or four CPUs. Stock and desktop give 2100 and 1500 µs respectively on four CPUs. The multiplier is recomputed when CPUs come online or go offline. Linear and unscaled modes are unchanged. The last recognized profile wins. Unknown values produce a warning. A late boot log reports the selected profile, number of online CPUs, normalized base and scaled value in nanoseconds.

The test uses a static ARM initramfs with two workers pinned to each active CPU. It checks timer sleeps, yields, affinity, normal exits and shutdown with no attached disks. These are configuration and functionality checks. They do not measure scheduling latency, FPS or energy. This build uses PREEMPT_NONE and HZ=100. QEMU reports Lima and HDMI initialization errors even on stock. Keep your board's installed kernel until boot media, video, input, Ethernet, temperature and sustained performance have been tested on hardware.

## Dev 1 · original patch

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
