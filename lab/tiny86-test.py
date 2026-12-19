"""Generate small i386 ELF files and exercise the interpreter's boundaries."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

runner = sys.argv[1:] or ["out/host-bridge"]
base = 0x8048000
entry = base + 84


def elf(data, flags=5, kind=1):
    header = struct.pack("<16sHHIIIIIHHHHHH", b"\x7fELF\x01\x01\x01", 2, 3, 1,
                         entry, 52, 0, 0, 52, 32, 1, 0, 0, 0)
    size = 84 + len(data)
    return header + struct.pack("<8I", kind, 0, base, base, size, size, flags, 4096) + data


def mov(reg, n):
    return bytes([0xb8 + reg]) + struct.pack("<I", n)


def output(data):
    code = mov(0, 4) + mov(3, 1) + mov(1, entry + 31) + mov(2, len(data))
    return elf(code + b"\xcd\x80\x31\xdb" + mov(0, 1) + b"\xcd\x80" + data)


with tempfile.TemporaryDirectory() as folder:
    p = Path(folder) / "sample.elf"

    def check(blob, status=125, stdout=b"", error=b""):
        p.write_bytes(blob)
        res = subprocess.run([*runner, "tiny86", p], capture_output=True, timeout=20)
        assert (res.returncode, res.stdout) == (status, stdout) and error in res.stderr, (
            res.returncode, res.stderr, len(res.stdout))

    loop = mov(1, 8) + b"\x31\xdb\x43\x49\x75\xfc" + mov(0, 1) + b"\xcd\x80"
    check(elf(loop), 8)
    check(output(b"a" * 16384), 0, b"a" * 16384)
    check(output(b"a" * 16385), error=b"output limit")
    check(output(b"\x1b[31m"), error=b"ASCII")
    check(elf(b"\xeb\xfe"), error=b"instruction limit")
    check(elf(loop, flags=4), error=b"unmapped")
    check(elf(loop, kind=3), error=b"dynamic")
    check(elf(mov(0, 5) + b"\xcd\x80"), error=b"guest service")
    check(elf(loop)[:82], error=b"static")
    check(elf(loop).ljust(1024 * 1024 + 1, b"\0"), error=b"static")
    check(elf(b"\x89\x00"), error=b"memory operands")
    print("Tiny86: 11 checks passed", runner)
