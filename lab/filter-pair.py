"""Alternate two already populated GTK processes under one Xvfb server."""
from contextlib import ExitStack
from pathlib import Path
import json, statistics, subprocess, sys

if len(sys.argv)!=3 or not __debug__:
    sys.exit("python3 -B lab/filter-pair.py OLD_ROOT NEW_ROOT")
script=Path(__file__).with_name("desktop-perf.py")
samples=[[],[]]
with ExitStack() as stack:
    workers=[]
    for path in sys.argv[1:]:
        proc=stack.enter_context(subprocess.Popen(
            [sys.executable,"-B",script,path,"--ui-search","--filter-worker"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True))
        workers.append(proc)
        for line in proc.stdout:
            if line.strip()=="READY":break
        else:raise RuntimeError(f"Worker failed for {path}")
    for i in range(10):
        for j in (0,1) if i%2==0 else (1,0):
            proc=workers[j]
            print("run",file=proc.stdin,flush=True)
            samples[j].append(float(proc.stdout.readline()))
    for proc in workers:
        proc.stdin.close()
        assert proc.wait(timeout=15)==0
print(json.dumps(dict(old=samples[0],new=samples[1],median_ms=list(map(statistics.median,samples)))))
