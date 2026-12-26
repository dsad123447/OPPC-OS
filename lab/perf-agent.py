"""Bounded local OPPC UI regression runner. Run as a normal Linux user."""
import argparse
import hashlib
import json
import os
import platform
import signal
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent

def sensors():
    mem = Path("/proc/meminfo").read_text().splitlines()
    free = next(int(s.split()[1]) for s in mem if s.startswith("MemAvailable:"))
    temps = []
    for path in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try:
            reading = int(path.read_text()) / 1000
            if reading >= -50:
                temps.append(reading)
        except (OSError, ValueError):
            pass
    return free // 1024, max(temps, default=None)

def observe(seconds):
    """Passive sampling works over SSH without a graphical session."""
    samples=[]
    prev=None
    for step in range(seconds+1):
        if step:
            time.sleep(1)
        counters=list(map(int,Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
        free,temp=sensors()
        mem={line.split(":")[0]:int(line.split()[1]) for line in
             Path("/proc/meminfo").read_text().splitlines() if line.startswith(("MemTotal:","SwapTotal:","SwapFree:"))}
        try:
            freq=int(Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq").read_text())/1000
        except (ValueError,OSError):
            freq=None
        if prev:
            delta=[a-b for a,b in zip(counters,prev)]
            total=max(1,sum(delta))
            samples.append(dict(cpu_pct=round(100*(total-delta[3]-delta[4])/total,1),
                                iowait_pct=round(100*delta[4]/total,1),available_mib=free,
                                used_mib=mem["MemTotal"]//1024-free,
                                swap_mib=(mem["SwapTotal"]-mem["SwapFree"])//1024,
                                temp_c=temp,cpu0_mhz=freq))
        prev=counters
    return {"samples":samples,"median":{name:median(row[name] for row in samples if row[name] is not None)
            for name in samples[0] if any(row[name] is not None for row in samples)}}

def guard():
    free, temp = sensors()
    if free < 128 or (temp is not None and temp >= 75):
        raise RuntimeError(f"guard: {free} MiB available, {temp} C")
    return free, temp

def video(path, software=False):
    """Measure a short local clip using the OPPC player profile and a private stats file."""
    clip = path.resolve(strict=True)
    if not clip.is_file() or clip.suffix.lower() != ".mp4":
        raise ValueError("choose a local MP4 file")
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        raise RuntimeError("run --video from the graphical desktop")
    with clip.open("rb") as stream:
        prefix = hashlib.sha256(stream.read(1024**2)).hexdigest()
    script = HERE.parent/"source/desktop/usr/share/lad/stats.lua"
    with tempfile.TemporaryDirectory() as work:
        stats = Path(work)/".config/lad/mpv-stats"
        stats.parent.mkdir(parents=True)
        cmd = ["mpv","--no-config","--load-scripts=no","--no-ytdl","--no-terminal",
               "--no-resume-playback","--audio=no","--length=12","--force-window=yes",
               "--profile=fast","--framedrop=vo","--demuxer-max-bytes=24MiB",
               "--demuxer-max-back-bytes=4MiB",
               *(["--vo=x11","--hwdec=no"] if software else ["--hwdec=auto-safe"]),
               "--script="+str(script),"--",str(clip)]
        guard()
        env=dict(os.environ, HOME=work, XDG_CACHE_HOME=work+"/.cache", XDG_CONFIG_HOME=work+"/.config")
        # Preserve access to the user's display without writing to the real mpv profile.
        env.setdefault("XAUTHORITY",str(Path.home()/".Xauthority"))
        start=time.monotonic()
        proc=sp.Popen(cmd,env=env,start_new_session=True)
        samples=[]
        try:
            while proc.poll() is None:
                if time.monotonic()-start>40:
                    raise RuntimeError("video timeout")
                samples.extend(observe(1)["samples"])
                guard()
            if proc.returncode or not stats.exists() or not samples:
                raise RuntimeError(f"mpv failed or stats missing (exit {proc.returncode})")
            fields=dict(line.split(" = ",1) for line in stats.read_text().splitlines())
            for name in ("frame-drop-count","decoder-frame-drop-count"):
                value=fields.get(name,"?")
                fields[name]=int(value) if value.isdecimal() else None
            if fields["frame-drop-count"] is None:
                raise RuntimeError("mpv provided no frame counter")
            return dict(mpv=fields, samples=samples, prefix_1mib_sha256=prefix,
                        bytes=clip.stat().st_size, median_cpu_pct=median(x["cpu_pct"] for x in samples),
                        elapsed_s=round(time.monotonic()-start,1))
        finally:
            stop(proc)

def pressure():
    # One low-priority worker, about half a core and 24 MiB. No disk writes.
    os.nice(10)
    pages = bytearray(24 * 1024**2)
    end = time.monotonic() + 155
    while time.monotonic() < end and os.getppid() != 1:
        start = time.monotonic()
        while time.monotonic() - start < .04:
            pages[::4096] = bytes([1]) * (len(pages) // 4096)
        time.sleep(.04)

def stop(proc):
    if proc is not None and proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()

def trial(root, loaded, strict, ui=False):
    free, temp = guard()
    if loaded and temp is None and platform.machine().startswith(("arm","aarch")):
        raise RuntimeError("no thermal readings on ARM; skipping load")
    worker = proc = None
    home = tempfile.TemporaryDirectory(dir="/tmp")
    try:
        if loaded:
            worker = sp.Popen([sys.executable, __file__, "--worker"], start_new_session=True)
        args = ["xvfb-run","-a","dbus-run-session","--",sys.executable,"-Bu",
                str(HERE/"desktop-perf.py"),str(root)]
        if strict:
            args.append("--strict")
        env=dict(os.environ, NO_AT_BRIDGE="1", G_DEBUG="fatal-criticals", HOME=home.name,
                 XDG_CACHE_HOME=home.name+"/.cache",XDG_CONFIG_HOME=home.name+"/.config",
                 XDG_DATA_HOME=home.name+"/.local/share", XDG_STATE_HOME=home.name+"/.local/state")
        env.pop("PYTHONOPTIMIZE",None)
        if ui:
            args=["xvfb-run","-a","-s","-screen 0 1024x700x24","dbus-run-session","--",
                  sys.executable,"-Bu",str(HERE/"files-ui.py"),"--checkout"]
            env["QA_LANG"]="ru"
        else:
            env["GIO_USE_VFS"]="local"
        start = time.monotonic()
        proc = sp.Popen(args, env=env, start_new_session=True,
            stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        while True:
            try:
                output = proc.communicate(timeout=1)[0]
                break
            except sp.TimeoutExpired:
                now, heat = guard()
                free = min(free, now)
                if heat is not None:
                    temp = max(temp or heat, heat)
                elif loaded and platform.machine().startswith(("arm","aarch")):
                    raise RuntimeError("lost thermal readings")
                if time.monotonic()-start > 150:
                    raise RuntimeError("UI timeout")
                if worker and worker.poll() is not None:
                    raise RuntimeError("load worker exited")
        if ui:
            if proc.returncode or "FILES_UI_OK" not in output.splitlines():
                raise RuntimeError(output[-1500:])
            return {"files_ui":"pass"}
        lines = [s[7:] for s in output.splitlines() if s.startswith("RESULT ")]
        if proc.returncode or len(lines)!=1:
            raise RuntimeError(output[-1500:])
        return dict(json.loads(lines[0]), elapsed_s=round(time.monotonic()-start,2),
                    min_available_mib=free, max_temp_c=temp)
    finally:
        stop(proc)
        stop(worker)
        home.cleanup()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--video", type=Path, help="play up to 12 seconds of a local MP4 on this display")
    parser.add_argument("--x11-software",action="store_true",help="test X11 without hardware decoding")
    parser.add_argument("--observe", type=int, metavar="SECONDS", help="passive sampling only (1..600 s)")
    parser.add_argument("--load", action="store_true")
    parser.add_argument("--ui", action="store_true",help="also exercise file operations in Xvfb")
    parser.add_argument("--rounds", type=int, choices=range(1,6), default=1)
    parser.add_argument("--out", type=Path, default=Path("oppc-report.json"))
    args = parser.parse_args()
    if args.x11_software and not args.video:
        parser.error("--x11-software requires --video")
    if args.out.exists() or args.out.is_symlink():
        parser.error("report already exists; choose a fresh --out path")
    roots = {"current":HERE.parent}
    if args.baseline:
        roots["baseline"]=args.baseline.resolve()
    runs=[]
    report=dict(machine=platform.machine(),kernel=platform.release(),cpus=os.cpu_count(),
                runs=runs,summary={},warnings=[])
    if args.video:
        if args.observe is not None or args.baseline or args.load or args.ui:
            parser.error("--video is a separate measurement")
        report["profile"]="x11-software" if args.x11_software else "oppc-auto"
        try:
            report.update(video(args.video,args.x11_software))
        except (OSError,ValueError,RuntimeError) as exc:
            report["error"]=str(exc)
            print(exc,file=sys.stderr)
            args.out.write_text(json.dumps(report,indent=2))
            return 1
        args.out.write_text(json.dumps(report,indent=2))
        print(report["mpv"])
        return 0
    if args.observe is not None:
        if not 1<=args.observe<=600 or args.baseline or args.load or args.ui:
            parser.error("--observe needs 1..600 seconds and cannot be combined with tests")
        report.update(observe(args.observe))
        args.out.write_text(json.dumps(report,indent=2))
        print(report["median"])
        return 0
    for loaded in ([False,True] if args.load else [False]):
        mode="load" if loaded else "idle"
        for index in range(args.rounds):
            for key in list(roots)[::(-1 if index%2 else 1)]:
                row=dict(mode=mode,build=key,round=index+1)
                try:
                    row.update(trial(roots[key],loaded,key=="current"))
                except (OSError,ValueError,RuntimeError) as exc:
                    row["error"]=str(exc)
                runs.append(row)
                print(json.dumps(row),flush=True)
                args.out.write_text(json.dumps(report,indent=2))
                if "error" in row:
                    return 1
        stats=report["summary"][mode]={}
        for key in roots:
            rows=[r for r in runs if r["mode"]==mode and r["build"]==key]
            stats[key]={m:median(r[m] for r in rows) for m in
                        ("menu_cpu_ms","files_cpu_ms","tasks_cpu_ms","scan_ms","peak_kib","disk_callbacks","elapsed_s")}
        if args.baseline:
            for name,val in stats["current"].items():
                if val > stats["baseline"][name]*1.15:
                    report["warnings"].append(f"{mode}: {name} up >15%")
    if args.ui:
        try:
            report.update(trial(HERE.parent,False,True,ui=True))
        except (OSError,ValueError,RuntimeError) as exc:
            report["files_ui_error"]=str(exc)
            args.out.write_text(json.dumps(report,indent=2))
            print(exc)
            return 1
    args.out.write_text(json.dumps(report,indent=2))
    print(report["warnings"])
    return 0

if __name__=="__main__":
    if sys.argv[1:]==["--worker"]:
        guard()
        pressure()
    else:
        def terminate(*_):
            raise SystemExit(143)
        signal.signal(signal.SIGTERM,terminate)
        sys.exit(main())
