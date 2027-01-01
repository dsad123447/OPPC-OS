"""Non-destructive checks. This file never opens a block device."""
import struct
import sys
import tempfile
from pathlib import Path
if sys.platform == 'win32':
    # Only the Linux-only service entry point takes a lock.
    import types
    sys.modules['fcntl'] = types.ModuleType('fcntl')
import grow

with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    n = 62500000
    mbr = bytearray(512)
    mbr[440:444] = bytes.fromhex('03ede7cb')
    mbr[510:] = b'\x55\xaa'
    mbr[450] = 0x83
    struct.pack_into('<II', mbr, 454, 8192, 10477535)

    # A virtual read-only stream supplies the first and last sectors without
    # allocating a 32 GB test file.
    class Header:
        def __init__(self):
            self.parts = {0: mbr}
        def open(self, mode, buffering):
            assert mode == 'rb' and not buffering
            self.offset = 0
            return self
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            pass
        def seek(self, offset):
            self.offset = offset
        def read(self, length):
            return bytes(self.parts.get(self.offset, bytes(length)))[:length]

    disk = Header()
    assert grow.layout(disk, n)[1] == grow.BASE
    for offset in (510, 440, 450, 454, 462, 466, 512, n * 512 - 512):
        if offset < 512:
            disk.parts[0] = mbr.copy()
            disk.parts[0][offset] = 17
        else:
            disk.parts[offset] = b'EFI PART'
        try:
            grow.layout(disk, n)
        except RuntimeError:
            pass
        else:
            raise AssertionError(offset)
        disk = Header()
    directory = folder / 'swap'
    grow.initial_swap(directory)
    assert (directory/'size').read_text() == '1\n'
    (directory/'size').write_text('3\n')
    grow.initial_swap(directory)
    assert (directory/'size').read_text() == '3\n'
    print('PASS: MBR constraints, other partitions, GPT, swap preferences')
