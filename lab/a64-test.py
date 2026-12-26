"""Run in a fresh build directory with the two interpreters and the demo ELF."""
from pathlib import Path
import struct
import subprocess
import tempfile

demo = Path("hello-a64.elf")
data = demo.read_bytes()
entry = data.index(struct.pack("<I", 0xD2E00024))  # movz x4,#1,lsl #48
assert data.count(data[entry:entry+4]) == 1


def run(cmd, path):
    p = subprocess.run([*cmd, str(path)], capture_output=True, timeout=30)
    return p.returncode, p.stdout, p.stderr


reference = run(["qemu-aarch64"], demo)
assert reference == (0, b"Hello, World! OPPC A64\n", b""), reference
runners = [["./host"], ["qemu-arm", "-cpu", "cortex-a7", "-L", "/usr/arm-linux-gnueabihf", "./oppc-a64"]]
window = Path("window.elf")
frame = run(["qemu-aarch64", "-L", "/usr/aarch64-linux-gnu", "-E",
             "LD_LIBRARY_PATH=.", "-E", "LD_BIND_NOW=1"], window)
assert frame[0] == 0 and len(frame[1]) == 128*80*3 and not frame[2], (frame[0],frame[2])
for cmd in runners:
    result = run(cmd + ["--rgb", "--lib", "libpixels.so"], window)
    assert result == frame, (result[0],result[2])
    rc, raw, msg = run(cmd, window)
    assert rc == 125 and not raw and b"missing DT_NEEDED" in msg
    print(cmd[0], "matches QEMU RGB and reports missing shared library")
Path("test.rgb").write_bytes(frame[1])
fib = Path("fib.elf")
expected = (0, b"0 1 1 2 3 5 8 13 21 34 55 89 144 \n", b"")
for cmd in [["qemu-aarch64"], *runners]:
    actual = run(cmd, fib)
    assert actual == expected, (cmd, actual)
    print(cmd[0], "recursive Fibonacci:", actual[1].decode().strip())
for cmd in runners:
    actual = run(cmd, demo)
    assert actual == reference, (cmd, actual)
    print(cmd[0], "matches qemu-aarch64:", actual[1].decode().strip())


def patch(*ops):
    code = struct.pack("<" + "I"*len(ops), *ops)
    return data[:entry] + code + data[entry+len(code):]


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "test.elf"
    # movz w0,40; movk x0,1,lsl #32; add w0,w0,2; mov x8,93; svc #0
    path.write_bytes(patch(0x52800500, 0xF2C00020, 0x11000800, 0xD2800BA8, 0xD4000001))
    path.chmod(0o700)
    for cmd in [["qemu-aarch64"], *runners]:
        assert run(cmd, path) == (42, b"", b""), cmd
    cases = [
        (data[:48], b"ELF64"),
        (data[:16] + b"\x03\x00" + data[18:], b"ET_DYN"),
        (data[:4] + b"\x01" + data[5:18] + b"\x03\x00" + data[20:], b"i386"),
        (data[:18] + b"\x03\x00" + data[20:], b"ELF64"),
        (data[:32] + b"\xff"*8 + data[40:], b"address"),
        (patch(0xFFFFFFFF), b"instruction"),
        (patch(0x14000000), b"instruction limit"),
        (patch(0x10000000, 0xF9000000), b"address"),  # write to .text
        (patch(0xD14043FF, 0x17FFFFFF), b"instruction limit"),  # SP arithmetic only
        (patch(0xD14043FF, 0xF90003E0, 0x17FFFFFE), b"address"),  # stack overflow
        (patch(0xD10007FF, 0xF90003E0), b"unaligned stack"),
        (patch(0xD4000001), b"syscall"),
        (patch(0xD2800020, 0xD2E00021, 0xD2800022, 0xD2800808, 0xD4000001), b"address"),
        (data.replace(b"Hello,", b"\x1bello,"), b"ASCII"),
    ]
    for payload, reason in cases:
        path.write_bytes(payload)
        for cmd in runners:
            rc, out, err = run(cmd, path)
            assert rc == 125 and not out and reason in err, (cmd, reason, rc, out, err)
    print("Exit status 42 and", len(cases), "rejection tests passed on both builds")
