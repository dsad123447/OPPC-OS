"""Compare Dev1 and Dev2 with identical data. Run from a Linux build guest."""
from pathlib import Path
import gc, os, random, runpy, statistics, sys, threading, time, tracemalloc

os.environ["OPPC_TASKS_BACKEND"]="python"
lib="source/desktop/usr/lib/lad"
old,new=(Path(s).resolve()/lib for s in sys.argv[1:3])
sys.path.insert(0,str(new))
storage=runpy.run_path(str(new/"storage.py"))
procs=[runpy.run_path(str(folder/"processes.py")) for folder in (old,new)]
root="/media/orangepi/backup/Архив за год/Фотографии/Исходники/"
items=[(root+f"Фото {i} 文件.txt", i%11==0, i, 0) for i in range(25000)]
random.Random(42).shuffle(items)
stop=threading.Event()
def old_sort(rows):
    rows.sort(key=lambda x:(not x[1],x[0].casefold()))
    return rows
def new_sort(rows):
    return storage["_ordered"](rows,root,stop)
assert old_sort(items[:])==new_sort(items[:])
def compare(fns):
    samples=[[],[]]
    for i in range(8):
        for j in (0,1) if i%2==0 else (1,0):
            gc.collect()
            start=time.process_time_ns()
            fns[j]()
            samples[j].append((time.process_time_ns()-start)/1e6)
    return [round(statistics.median(s),2) for s in samples]
print("SORT_CPU_MS", compare((lambda:old_sort(items[:]),lambda:new_sort(items[:]))),flush=True)
sizes=[]
for sort in (old_sort,new_sort):
    rows=items[:]
    tracemalloc.start()
    sort(rows)
    sizes.append(tracemalloc.get_traced_memory()[1])
    tracemalloc.stop()
print("SORT_PEAK_BYTES", sizes,flush=True)
def snapshots(i):
    for _ in range(4):
        rows=list(procs[i]["snapshot"]())
        assert any(p[0]==os.getpid() and p[6]==os.getuid() for p in rows)
print("SNAPSHOT_4_CPU_MS", compare((lambda:snapshots(0),lambda:snapshots(1))),flush=True)
stop.set()
assert new_sort(items[:])==[]
print("ORDER_CANCEL_PID_OK")
