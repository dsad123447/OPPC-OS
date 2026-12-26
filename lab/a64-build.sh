#!/bin/sh
# Run from the project root on Debian 13 amd64 with Rust 1.85 and armhf std.
set -eu
mkdir -p out/a64
aarch64-linux-gnu-as lab/a64-pixels.s -o out/a64/pixels.o
aarch64-linux-gnu-as lab/a64-window.s -o out/a64/window.o
aarch64-linux-gnu-ld -shared --hash-style=both -soname libpixels.so -o out/a64/libpixels.so out/a64/pixels.o
aarch64-linux-gnu-ld -pie -dynamic-linker /lib/ld-linux-aarch64.so.1 -o out/a64/window.elf out/a64/window.o -Lout/a64 -lpixels
aarch64-linux-gnu-gcc -nostdlib -static -fno-stack-protector -mgeneral-regs-only -O1 \
    -fno-optimize-sibling-calls -o out/a64/fib.elf lab/a64-fib.c
aarch64-linux-gnu-as lab/a64.s -o out/a64/demo.o
aarch64-linux-gnu-ld -static -o out/a64/hello-a64.elf out/a64/demo.o
rustc --edition 2021 source/rust/a64.rs -o out/a64/host
rustc --edition 2021 ${ARM_SYSROOT:+--sysroot "$ARM_SYSROOT"} \
    --target armv7-unknown-linux-gnueabihf -C linker=arm-linux-gnueabihf-gcc \
    -C opt-level=s -C strip=symbols -C panic=abort source/rust/a64.rs -o out/a64/oppc-a64
cd out/a64
chmod 755 hello-a64.elf fib.elf window.elf
python3 ../../lab/a64-test.py
chmod 644 hello-a64.elf fib.elf window.elf
