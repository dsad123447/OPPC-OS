#!/bin/sh
set -eu
mkdir -p out
rustc --edition 2021 -O source/rust/bridge.rs -o out/host-bridge
rustc --edition 2021 ${ARM_SYSROOT:+--sysroot "$ARM_SYSROOT"} --target armv7-unknown-linux-gnueabihf -C linker=arm-linux-gnueabihf-gcc -C opt-level=s -C strip=symbols -C panic=abort source/rust/bridge.rs -o out/bridge-rs
ls -lh out/bridge-rs
out/host-bridge out/bridge-rs
qemu-arm -L /usr/arm-linux-gnueabihf out/bridge-rs out/host-bridge
