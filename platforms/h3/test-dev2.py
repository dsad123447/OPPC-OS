"""Boot a diskless QEMU H3 for every scheduler case. Pass directory with boot/ and probe.gz."""
from pathlib import Path
import argparse, re, subprocess as sp

CASES = (
    ("default", "", 4, "stock", 700000, 2100000),
    ("stock", "oppc_sched=stock", 4, "stock", 700000, 2100000),
    ("desktop", "oppc_sched=desktop", 4, "desktop", 500000, 1500000),
    ("balanced", "oppc_sched=balanced", 4, "balanced", 700000, 1400000),
    ("single", "maxcpus=1 oppc_sched=balanced", 1, "balanced", 700000, 700000),
    ("dual", "maxcpus=2 oppc_sched=balanced", 2, "balanced", 700000, 1400000),
    ("unknown", "oppc_sched=invalid", 4, "stock", 700000, 2100000),
    ("reset", "oppc_sched=balanced oppc_sched=stock", 4, "stock", 700000, 2100000),
)
EXTRA = (
    ("responsive", "oppc_sched=responsive", 4, "responsive", 700000, 2100000),
    ("responsive1", "maxcpus=1 oppc_sched=responsive", 1, "responsive", 700000, 700000),
    ("responsive2", "maxcpus=2 oppc_sched=responsive", 2, "responsive", 700000, 1400000),
    ("disable", "oppc_sched=responsive oppc_sched=stock", 4, "stock", 700000, 2100000),
    ("restore", "oppc_sched=balanced oppc_sched=responsive oppc_sched=invalid", 4, "responsive", 700000, 2100000),
)
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--qemu", default="qemu-system-arm")
    parser.add_argument("--logs", type=Path, default=Path("qemu-logs"))
    args = parser.parse_args()
    args.logs.mkdir(exist_ok=True, parents=True)
    boot = args.folder / "boot"
    cmd = [args.qemu, "-machine", "orangepi-pc", "-m", "1024", "-smp", "4",
           "-display", "none", "-serial", "stdio", "-monitor", "none", "-nic", "none",
           "-no-reboot", "-kernel", boot/"zImage", "-dtb", boot/"sun8i-h3-orangepi-pc.dtb",
           "-initrd", args.folder/"probe.gz", "-append"]
    failed = []
    release=(boot/"version").read_text().strip()
    if release not in ("6.18.66-oppc031d2-sunxi","6.18.66-oppc032d1-sunxi","6.18.66-oppc-meridian-sd"):
        raise SystemExit("Unknown test kernel")
    dev32=release in ("6.18.66-oppc032d1-sunxi","6.18.66-oppc-meridian-sd")
    for case, flags, n, profile, base, size in CASES+(EXTRA if dev32 else ()):
        path = args.logs/(case+".log")
        try:
            with path.open("wb") as stream:
                status = sp.run(cmd+["console=ttyS0,115200 panic=1 "+flags], stdout=stream,
                                stderr=sp.STDOUT, timeout=60, creationflags=getattr(sp,"CREATE_NO_WINDOW",0)).returncode
        except sp.TimeoutExpired:
            status = -1
        log = path.read_text(errors="replace")
        expected = [f"OPPC_SCHED profile={profile} online={n} base_ns={base} slice_ns={size}",
                    f"model=Xunlong Orange Pi PC cpus={n}",
                    f"OPPC_STRESS children={n*2} failed=0 rounds=128", "OPPC_H3_INIT_OK",
                    "reboot: Power down"]
        if case in ("unknown","restore"):
            expected.append("OPPC: ignoring unknown scheduler profile")
        if dev32 and profile!="responsive":
            expected.append("OPPC_WAKES active=0 delta=0")
        missing = [line for line in expected if not any(row.endswith(line) for row in log.splitlines())]
        if profile=="responsive" and not re.search(r"OPPC_WAKES active=1 delta=[1-9]\d*\b",log):
            missing.append("wakeups shortened during stress")
        if "OPPC_PROBE release="+release+" machine=armv7l " not in log:
            missing.append("matching ARM kernel release")
        if status or missing or re.search(r"Kernel panic|BUG:|WARNING: CPU:|Oops:", log):
            failed.append(case)
            print("FAIL", case, status, missing, path, flush=True)
        else:
            print("PASS", case, n, profile, size, flush=True)
    if failed:
        raise SystemExit("Failed: " + ", ".join(failed))

if __name__ == "__main__":
    main()
