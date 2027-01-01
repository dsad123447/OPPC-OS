"""One-shot expansion for the OPPC Orange Pi PC microSD image."""
from pathlib import Path
import fcntl
import os
import re
import struct
import subprocess
import sys

START = 8192
BASE = 10477535
STATE = Path('/var/lib/oppc-card')
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C'}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def run(*cmd, data=None):
    return subprocess.run(cmd, check=True, input=data, text=True, env=ENV,
                          stdout=subprocess.PIPE).stdout.strip()


def sysnum(node, prop):
    return int((node / prop).read_text())


def layout(disk, sectors):
    require(START + BASE <= sectors <= 2**32 - 1, 'unsupported capacity')
    with disk.open('rb', buffering=0) as device:
        mbr = device.read(512)
        require(mbr[510:] == b'\x55\xaa' and mbr[440:444].hex() == '03ede7cb',
                'not the OPPC SD image')
        require(mbr[446] == 0 and mbr[450] == 0x83 and not any(mbr[462:510]),
                'expected one Linux partition')
        start, length = struct.unpack_from('<II', mbr, 454)
        require(start == START and BASE <= length <= sectors - START, 'unexpected root geometry')
        for sector in (1, sectors - 1):
            device.seek(sector * 512)
            require(device.read(8) != b'EFI PART', 'GPT signature, manual inspection needed')
        return mbr, length


def fs_bytes(part):
    with part.open('rb', buffering=0) as device:
        device.seek(1024)
        sb = device.read(1024)
    require(len(sb) == 1024 and sb[56:58] == b'\x53\xef' and
            sb[120:136].rstrip(b'\0') == b'armbi_root', 'unexpected ext4 identity')
    require(struct.unpack_from('<I', sb, 24)[0] == 2, 'expected 4 KiB blocks')
    require(struct.unpack_from('<I', sb, 336)[0] == 0, 'unexpected large filesystem')
    return struct.unpack_from('<I', sb, 4)[0] * 4096


def root_partition():
    require('xunlong,orangepi-pc' in Path('/proc/device-tree/compatible').read_bytes().decode().split('\0'),
            'unsupported board')
    require('PRETTY_NAME="OPPC OS ' in Path('/etc/os-release').read_text(), 'not OPPC')
    require(not any(Path('/root', flag).exists() for flag in ('.no_rootfs_resize', '.rootfs_resize')),
            'custom resize policy detected')
    device = os.stat('/').st_dev
    root = Path('/sys/dev/block', f'{os.major(device)}:{os.minor(device)}').resolve(strict=True)
    require(re.fullmatch('mmcblk[0-9]+p1', root.name) and root.name == root.parent.name+'p1'
            and (root.parent/'device/type').read_text().strip() == 'SD', 'root is not SD partition 1')
    require(os.stat('/dev/'+root.name).st_rdev == device, 'root device changed')
    return root


def grow(root, mountpoint, state):
    parent = root.parent
    disk, part = Path('/dev', parent.name), Path('/dev', root.name)
    dev = os.stat(mountpoint).st_dev
    require(dev == os.stat(part).st_rdev, 'mounted filesystem mismatch')
    require(run('findmnt', '-nro', 'FSTYPE', '-T', mountpoint) == 'ext4' and
            'rw' in run('findmnt', '-nro', 'OPTIONS', '-T', mountpoint).split(','), 'need writable ext4')
    require(sysnum(parent, 'queue/logical_block_size') == 512 and sysnum(parent, 'ro') == 0,
            'unsupported medium')
    require(sysnum(root, 'partition') == 1 and sysnum(root, 'start') == START and
            list(parent.glob('*/partition')) == [root/'partition'], 'unexpected partition layout')
    sectors = sysnum(parent, 'size')
    target = sectors - START
    before, length = layout(disk, sectors)
    require(sysnum(root, 'size') == length, 'kernel partition map stale, reboot required')
    original = fs_bytes(part)
    require(1309691 * 4096 <= original <= length * 512, 'ext4 size mismatch')
    print(f'OPPC_CARD partition={length} target={target} filesystem={original}', flush=True)
    if length < target:
        backup = state / 'initial-mbr.bin'
        if not backup.exists():
            with backup.open('xb') as f:
                f.write(before)
                f.flush()
                os.fsync(f.fileno())
        require(backup.read_bytes() == before, 'previous backup differs, inspect manually')
        require(layout(disk, sectors)[0] == before, 'partition map changed')
        # -N preserves all unspecified fields. Do not delete/recreate the partition.
        run('sfdisk', '--lock=yes', '--no-reread', '--no-tell-kernel',
            '--wipe', 'never', '--wipe-partitions', 'never', '-N', '1', disk,
            data=f'start={START}, size={target}, type=83\n')
        after, written = layout(disk, sectors)
        require(written == target and after[:446] == before[:446], 'partition verification failed')
        if sysnum(root, 'size') != target:
            run('partx', '--update', '--nr', '1', disk)
    require(sysnum(root, 'size') == target and sysnum(root, 'start') == START,
            'kernel has not accepted the new end, reboot required')
    expected = (target // 8) * 4096
    if original < expected:
        run('resize2fs', part)
    require(fs_bytes(part) == expected and layout(disk, sectors)[1] == target,
            'filesystem not fully grown')
    print(f'OPPC_CARD_OK bytes={expected}', flush=True)


def initial_swap(directory):
    # Keep deliberate choices and previously allocated swap untouched.
    directory.mkdir(mode=0o700, exist_ok=True)
    if not any((directory/name).exists() for name in ('size', 'managed', 'swapfile', 'swap.new')):
        with (directory/'size').open('x') as choice:
            choice.write('1\n')


def main():
    require(os.geteuid() == 0, 'root required')
    root = root_partition()
    STATE.mkdir(mode=0o700, exist_ok=True)
    with (STATE/'grow.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        grow(root, '/', STATE)
        if Path('/usr/local/sbin/oppc-swap').exists():
            initial_swap(Path('/var/lib/oppc'))
        (STATE/'verified').touch()
        if Path('/var/lib/lad').is_dir():
            Path('/var/lib/lad/storage-grown').touch()


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'OPPC_CARD_STOP {error}', file=sys.stderr)
        sys.exit(1)
