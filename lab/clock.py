import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/"lib/lad"))
import regions
zones=regions.catalog()
assert len(zones)>200 and len(zones["RU"])>=10
assert regions.offset("Europe/Moscow")=="UTC+03:00"
assert regions.offset("Asia/Kathmandu")=="UTC+05:45"
for lang in ("ru","zh","en"):
    names=regions.names(lang)
    assert all(k in names for k in zones)
apply=runpy.run_path(str(Path(sys.argv[1])/"lib/lad/set-clock"))["apply"]
calls=[]
def record(cmd,**kw):calls.append(cmd)
for bad in ["../../etc/shadow","--help","Europe/Nowhere",""]:
    try:apply(bad,record)
    except ValueError:pass
    else:raise AssertionError(bad)
assert not calls
apply("Europe/Moscow",record)
assert calls[0][1:]==["set-timezone","Europe/Moscow"] and calls[1][1:]==["set-ntp","true"]
print("CLOCK_OK",len(zones),len(zones["RU"]))
