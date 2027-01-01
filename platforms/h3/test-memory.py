"""Compare lab images in QEMU using one device tree, initramfs and command line."""
import argparse
import hashlib
import json
import re
import statistics
import subprocess
from pathlib import Path


def boot(qemu, kernel, dtb, ramdisk, log_path, version):
    command = [qemu, "-machine", "orangepi-pc", "-m", "1024", "-smp", "4",
               "-display", "none", "-serial", "stdio", "-monitor", "none",
               "-nic", "none", "-no-reboot", "-kernel", kernel,
               "-dtb", dtb, "-initrd", ramdisk,
               "-append", "console=ttyS0,115200 panic=1 oppc_sched=stock"]
    with log_path.open("wb") as stream:
        subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = log_path.read_text(errors="replace")
    for marker in ["OPPC_MEMORY_KERNEL " + version, "OPPC_MEMORY_OK", "reboot: Power down",
                   "OPPC_SCHED profile=stock online=4"]:
        if marker not in log:
            raise RuntimeError(f"{log_path}: missing {marker}")
    if re.search(r"Kernel panic|BUG:|WARNING: CPU:|Oops:|OPPC_MEMORY_FAIL", log):
        raise RuntimeError(f"{log_path}: kernel or test error")
    rows = {}
    for stage, values in re.findall(r"OPPC_MEMORY stage=(\w+) (.+)", log):
        rows[stage] = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", values)}
    if version.endswith("meridian-sd"):
        loaded = re.search(r"OPPC_MODULES loaded=([1-9]\d*)", log)
        if not loaded or set(rows) != {"boot", "loaded"}:
            raise RuntimeError(f"{log_path}: no successful NFS module load")
        rows["module_count"] = int(loaded[1])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dev032", type=Path)
    parser.add_argument("meridian", type=Path)
    parser.add_argument("ramdisk", type=Path)
    parser.add_argument("--qemu", default="qemu-system-arm")
    parser.add_argument("--logs", type=Path, default=Path("memory-logs"))
    args = parser.parse_args()
    args.logs.mkdir(exist_ok=True, parents=True)
    dtb = args.dev032 / "boot/sun8i-h3-orangepi-pc.dtb"
    if dtb.read_bytes() != (args.meridian / "boot" / dtb.name).read_bytes():
        raise RuntimeError("Device trees must match")
    images = {"dev032": args.dev032 / "boot/zImage", "meridian": args.meridian / "boot/zImage"}
    versions = {"dev032": "6.18.66-oppc032d1-sunxi", "meridian": "6.18.66-oppc-meridian-sd"}
    runs = {k: [] for k in images}
    for i in range(3):
        for key, kernel in images.items():
            path = args.logs / f"{key}-{i+1}.log"
            row = boot(args.qemu, kernel, dtb, args.ramdisk, path, versions[key])
            runs[key].append(row)
            print(key, i + 1, row["boot"], flush=True)
    totals = {k: {field: statistics.median(r["boot"][field] for r in results)
                  for field in ("total_kib", "available_kib", "slab_kib")} for k, results in runs.items()}
    report = {"runs": runs, "median": totals,
              "zImage_bytes": {k: p.stat().st_size for k, p in images.items()},
              "sha256": {k: hashlib.sha256(p.read_bytes()).hexdigest()
                         for k, p in dict(images, initrd=args.ramdisk, dtb=dtb).items()}}
    (args.logs / "memory.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", totals)


if __name__ == "__main__":
    main()
