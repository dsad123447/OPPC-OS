"""Run under xvfb-run with the same GTK, icons and CPU for both builds."""
import os
import sys
import tempfile
import time
import json
import resource
import threading
from pathlib import Path
from types import SimpleNamespace

tmp = tempfile.TemporaryDirectory()
base = Path(tmp.name)
os.environ.update(HOME=str(base), XDG_CONFIG_HOME=str(base/".config"),
                  XDG_DATA_HOME=str(base/"data"), OPPC_TASKS_BACKEND="python")
usr = Path(sys.argv[1]).resolve()/"source/desktop/usr"
def load(name):
    # Use the test checkout rather than the desktop installed in the VM.
    code = (usr/"bin"/name).read_text().replace("/usr/lib/lad", str(usr/"lib/lad"))
    code = code.replace("/usr/share/lad/", str(usr/"share/lad")+"/")
    env = {"__name__":"test"}
    exec(compile(code, name, "exec"),env)
    return env

if "--tasks" in sys.argv:
    tasks=load("oppc-tasks")
    Gtk=tasks["Gtk"]
    mgr=tasks["Manager"]()
    mgr.set_application_id(None)
    mgr.register(None)
    mgr.do_activate()
    start=time.process_time()
    for _ in range(5):mgr.refresh()
    print("TASKS_MS",round(1000*(time.process_time()-start),1),flush=True)
    assert len(mgr.sort)>0
    mgr.search.set_text("OPPC-no-such-process-000")
    mgr.search.emit("search-changed")
    assert len(mgr.sort)==0
    if "--strict" in sys.argv:
        assert mgr.detail.get_text().endswith("  0")
    mgr.search.set_text(str(os.getpid()))
    mgr.search.emit("search-changed")
    mgr.mine.set_active(True)
    assert any(row[1]==os.getpid() for row in mgr.sort)
    assert all(row[5]==os.getuid() for row in mgr.sort)
    mgr.mine.set_active(False)
    mgr.search.set_text("")
    mgr.search.emit("search-changed")
    if hasattr(tasks["Manager"],"details"):
        mgr.details()
        assert len(mgr.sort)>0
        mgr.tree.get_selection().select_path(next(row.path for row in mgr.sort if row[1]==os.getpid()))
        checked=[]
        def close_dialog():
            for win in Gtk.Window.list_toplevels():
                if isinstance(win,Gtk.MessageDialog):
                    checked.append(win.get_property("secondary-text"))
                    win.response(Gtk.ResponseType.CLOSE)
                    return False
            return False
        tasks["GLib"].idle_add(close_dialog)
        mgr.details()
        assert checked and len(checked[0].splitlines())==6
    mgr.win.destroy()
    sys.exit(0)

apps = base/"data/applications"
apps.mkdir(parents=True)
for n in range(40):
    (apps/f"test{n:02d}.desktop").write_text(
        f"[Desktop Entry]\nType=Application\nName=Studio {n:02d}\nComment=Тест 画面\nExec=/bin/true\n")
env = load("lad-start")
Gtk,gio = env["Gtk"],env["Gio"]
items = [gio.DesktopAppInfo.new(f"test{n:02d}.desktop") for n in range(40)]
env["Gio"] = SimpleNamespace(AppInfo=SimpleNamespace(get_all=lambda:items),
    File=gio.File, FileIcon=gio.FileIcon,
    DesktopAppInfo=gio.DesktopAppInfo, ThemedIcon=gio.ThemedIcon, AppInfoMonitor=gio.AppInfoMonitor)
env["DEFAULTS"]=["test02.desktop","test00.desktop"]
app = env["Start"]()
app.set_application_id(None)
app.register(None)
app.do_activate()
assert [a.get_id() for a in app.rows] == env["DEFAULTS"]
app.switch(None,1)
assert len(app.rows)==40
def finish_rows():
    # Exercise the actual GLib idle handler, including stale-query cancellation.
    context=env["GLib"].MainContext.default()
    deadline=time.monotonic()+15
    while getattr(app,"batch",0):
        assert time.monotonic()<deadline, "menu stopped adding rows"
        context.iteration(False)
    assert [c.app.get_id() for c in app.list.get_children() if hasattr(c,"app")] == [a.get_id() for a in app.rows]

if hasattr(app,"batch"):
    assert app.batch and 0<len(app.list.get_children())<40
    app.entry.set_text("studio 01")
    app.refresh()
    assert not app.batch and len(app.list.get_children())==1
    app.switch(None,1)
finish_rows()
def search(q):
    app.entry.set_text(q)
    app.refresh()
    finish_rows()
original = app.list.get_children()
start = time.process_time()
for q in ["s","st","stu","stud","studio 0","studio 01"]:
    search(q)
elapsed = time.process_time()-start
metrics={"menu_cpu_ms":round(elapsed*1000,1)}
assert len(app.rows)==1 and app.rows[0].get_display_name()=="Studio 01"
print("MENU 40 apps, 6 refreshes, CPU ms",round(1000*elapsed,1),
      "first matching widget retained",app.list.get_children()[0]==original[1],flush=True)
if "--ui-search" in sys.argv:
    assert app.list.get_children()[0]==original[1]
    back=time.process_time()
    for q in ["studio 0","studio","stu","","STUDIO 01"]:search(q)
    metrics["menu_expand_cpu_ms"]=round(1000*(time.process_time()-back),1)
for q,n in [("ТЕСТ",40),("画面",40),("absent",0),("test04",1)]:
    search(q)
    assert len(app.rows)==n
app.toggle_pin(None,"test04.desktop")
app.switch(None,0)
assert [a.get_id() for a in app.rows]==env["DEFAULTS"]+["test04.desktop"]
app.toggle_pin(None,"test04.desktop")
assert len(app.rows)==2
if hasattr(app,"launch_first"):
    assert app.list.get_row_at_index(0).pinned
    seen=[]
    app.launch=lambda a:seen.append(a.get_id())
    app.entry.set_text("studio 33")
    app.entry.emit("activate")
    assert seen==["test33.desktop"]
if "--ui-search" in sys.argv:
    app.switch(None,1)
    search("absent")
    if hasattr(app,"saved_rows"):assert len(app.saved_rows)<=40
    search("")
    assert len(app.rows)==40 and all(c.get_visible() for c in app.list.get_children())
    search("studio 33")
    removed=items.pop(33)
    app.apps_changed()
    assert not app.rows
    items.append(removed)
    app.apps_changed()
    assert [a.get_id() for a in app.rows]==["test33.desktop"]
    app.switch(None,0)
    assert [a.get_id() for a in app.rows]==env["DEFAULTS"]
if "--limits" in sys.argv:
    for i in range(40,100):
        path=apps/f"test{i}.desktop"
        path.write_text(f"[Desktop Entry]\nType=Application\nName=Studio {i}\nExec=/bin/true\n")
        items.append(gio.DesktopAppInfo.new_from_filename(str(path)))
    app.apps_changed()
    app.switch(None,1)
    assert len(app.rows)==100
    for q in ["absent","Studio 3","Studio 39","absent"]:
        search(q)
        assert len(app.saved_rows)<=40
    app.toggle_pin(None,"test39.desktop")
    search("")
    assert len(app.rows)==100 and app.list.get_row_at_index(39).pinned
    assert all(c.get_visible() for c in app.list.get_children())
    print("MENU_LIMIT_OK",len(app.rows),flush=True)
app.window.destroy()

files=load("oppc-home")
explorer=files["Explorer"]
w=explorer.__new__(explorer)
Gtk.Window.__init__(w)
w.view_stack=Gtk.Stack()
w.icons=False
w.remember=lambda:None
w.build_views()
insert=getattr(w,"append_file",w.model.append)
insert(("large","large","text-x-generic","","",2**34,2**32,False))
assert list(w.model[0])[5:]==[2**34,2**32,False]
w.model.clear()
if hasattr(w,"folded_names"):w.folded_names.clear()
w.search=Gtk.SearchEntry()
w.status=Gtk.Label()
w.history=SimpleNamespace(path="/qa")
start=time.process_time()
for i in range(1000):
    insert((str(i),f"Тест {i}","folder","","",0,0,True))
assert len(w.filtered)==1000
metrics["insert_cpu_ms"]=round(1000*(time.process_time()-start),1)
filter_start=time.process_time()
for q in ("т","те","тест 9","тест 99"):
    if "--ui-search" in sys.argv:
        # Measure the actual SearchEntry handler in both checkouts, including no-op queries.
        w.search.set_text(q)
        w.refilter()
    else:
        w.query=q
        w.filtered.refilter()
metrics["filters_cpu_ms"]=round(1000*(time.process_time()-filter_start),1)
assert len(w.filtered)==11
print("FILES 1000 rows, 4 filters, CPU ms",round(1000*(time.process_time()-start),1),flush=True)
metrics["files_cpu_ms"]=round(1000*(time.process_time()-start),1)
if "--ui-search" in sys.argv:
    # Each iteration starts and ends at the same prefix, with eleven results.
    def expand():
        back=time.process_time()
        for q,n in [("тест 9",111),("т",1000),("нет",0),("нет!",0),("ТЕСТ 99",11)]:
            w.search.set_text(q)
            w.refilter()
            assert len(w.filtered)==n,(q,len(w.filtered))
        return round(1000*(time.process_time()-back),1)
    metrics["files_expand_cpu_ms"]=expand()
    if "--repeat-filters" in sys.argv:
        print("BACKSPACE",json.dumps([expand() for _ in range(5)]),flush=True)
    if "--filter-worker" in sys.argv:
        print("READY",flush=True)
        for line in sys.stdin:
            if line.strip()!="run":break
            print(expand(),flush=True)
        w.destroy()
        sys.exit(0)
for _ in range(4):
    w.toggle_view()
    assert (w.grid if w.icons else w.tree).get_model()==w.filtered
    assert len(w.filtered)==11
GLib=files["GLib"]
events=[]
w.disk_timer=0
w.dead=False
w.fetch_disks=lambda:events.append(time.monotonic()) or False
for _ in range(20):w.hardware()
loop=GLib.MainLoop()
GLib.timeout_add(850,loop.quit)
loop.run()
metrics["disk_callbacks"]=len(events)
assert events
if "--strict" in sys.argv:assert len(events)==1,events
if "--limits" in sys.argv:
    w.search.set_text("empty")
    w.refilter()
    w.search.set_text("empty-new")
    w.refilter()
    # Two no-match queries in a row must still update the predicate for arriving rows.
    for i in range(1000,16385):
        name="empty-new.txt" if i==16384 else f"empty-{i}.txt"
        insert((str(i),name,"text-x-generic","","",2**34+i,i,False))
    assert w.folded_names is None and len(w.model)==16385
    assert len(w.filtered)==1 and w.filtered[0][1]=="empty-new.txt"
    assert w.filtered[0][5]==2**34+16384
    w.search.set_text("empty-16383")
    w.refilter()
    assert len(w.filtered)==1 and w.filtered[0][5]==2**34+16383
    print("FILES_LIMIT_OK",len(w.model),flush=True)
w.destroy()
folder=base/"items"
folder.mkdir()
for i in range(500):(folder/f"Фото {i}.txt").touch()
(folder/".hidden").touch()
cancel=threading.Event()
start=time.monotonic()
assert len(files["scan"](folder,False,cancel))==500
metrics["scan_ms"]=round(1000*(time.monotonic()-start),1)
cancel.set()
assert files["scan"](folder,True,cancel)==[]
import subprocess
child=subprocess.check_output([sys.executable, "-B", __file__, sys.argv[1], "--tasks"]+
                              (["--strict"] if "--strict" in sys.argv else []),text=True,timeout=45)
metrics["tasks_cpu_ms"]=float(next(line.split()[1] for line in child.splitlines() if line.startswith("TASKS_MS ")))
metrics["peak_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print("RESULT",json.dumps(metrics),flush=True)
print("OK")
