"""Run with the host build of files-rs.so beside storage.py."""
import os, sys, tempfile, time, threading, statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"source/desktop/usr/lib/lad"))
import storage
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for i in range(1500):
        (p/f"Тест {i} 文件.txt").touch()
    (p/"dir").mkdir()
    (p/"hidden link").symlink_to("dir")
    (p/"bad link").symlink_to("missing")
    (p/"loop").symlink_to("loop")
    (p/".hidden").touch()
    (p/"new\nline").write_bytes(b"012345")
    os.close(os.open(os.fsencode(p)+b"/bad\xff",os.O_CREAT|os.O_WRONLY,0o600))
    cancel=threading.Event()
    methods=[storage._python_scan,storage._native_scan]
    results=[[],[]]
    for i in range(6):
        rows={}
        for idx in [0,1] if i%2==0 else [1,0]:
            start=time.process_time()
            rows[idx]=methods[idx](p,i%2==0,cancel)
            results[idx].append((time.process_time()-start)*1000)
        assert rows[0]==rows[1] and len(rows[0])==1505+(i%2==0)
        assert any(path==str(p/"loop") and not folder for path,folder,*_ in rows[0])
    class Stop:
        n=0
        def is_set(self):
            self.n+=1
            return self.n>=3
    assert storage._native_scan(p,True,Stop())==[]
    print("scan parity, cancel OK. CPU median ms Python / Rust:",*[round(statistics.median(a),2) for a in results])
