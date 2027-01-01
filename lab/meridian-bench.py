#!/usr/bin/python3
"""Measure a staged /usr in an isolated Xvfb session. No apps are launched."""
import os, sys, json, statistics, time, resource, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

tmp=TemporaryDirectory()
home=Path(tmp.name)
usr=Path(sys.argv[1]).resolve()
os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),
    XDG_DATA_HOME=str(home/'.local/share'),XDG_CACHE_HOME=str(home/'.cache'),
    XDG_DATA_DIRS=f'{usr}/share:/usr/share',PATH=f"{usr}/bin:"+os.environ["PATH"],
    LANGUAGE="en",NO_AT_BRIDGE="1",GTK_THEME="Adwaita:dark")
data=home/'.local/share/applications'
data.mkdir(parents=True)
for i in range(96):
    (data/f'suite-{i:02}.desktop').write_text(
        f"[Desktop Entry]\nType=Application\nName=Suite program {i:02}\nExec=/bin/true\nIcon=folder\n")
conf=home/'.config/lad'
conf.mkdir(parents=True)
(conf/'pins.json').write_text(json.dumps([f'suite-{i:02}.desktop' for i in range(6)]))
src=(usr/'bin/lad-start').read_text().replace('/usr/lib/lad',str(usr/'lib/lad')).replace('/usr/share/lad',str(usr/'share/lad'))
module={'__name__':'bench'}
exec(compile(src,'lad-start','exec'),module)
Gtk,GLib,Gdk=(module[k] for k in ('Gtk','GLib','Gdk'))
app=module['Start']()
assert app.register() and not app.get_is_remote()
display=Gdk.Display.get_default()
ctx=GLib.MainContext.default()
def until(done):
    deadline=time.monotonic()+15
    while not done():
        if time.monotonic()>deadline: raise TimeoutError('No frame')
        if not ctx.iteration(False): time.sleep(.001)
def paint(action):
    start=time.perf_counter()
    action()
    w=app.window
    seen=[]
    clock=w.get_frame_clock()
    handler=clock.connect('after-paint',lambda *_: seen.append(True))
    w.queue_draw()
    until(lambda:seen)
    clock.disconnect(handler)
    display.sync()
    return round((time.perf_counter()-start)*1000,1)
def close():
    w=app.window
    w.close()
    until(lambda:not w.get_visible())
    display.sync()
result={'first_ms':paint(app.activate)}
assert len(app.rows)==6
close()
result['reopen_ms']=[]
for i in range(9):
    result['reopen_ms'].append(paint(app.activate))
    assert len(app.rows)==6 and app.entry.get_text()==''
    if i<8:close()
result['median_ms']=statistics.median(result['reopen_ms'])
def external():
    command=usr/'bin/oppc-start'
    if not command.exists():command=usr/'bin/lad-start'
    caller=subprocess.Popen([str(command)])
    until(lambda:app.window is not None and app.window.get_visible())
    until(lambda:caller.poll() is not None)
    assert caller.returncode==0
result['command_ms']=[]
for i in range(3):
    close()
    result['command_ms'].append(paint(external))
    assert len(app.rows)==6
def search(text):
    app.entry.set_text(text)
    app.refresh()
result['first_results_ms']=paint(lambda:search('suite program'))
assert len(app.rows)==96
assert any(getattr(w,'app',None) for w in app.list.get_children())
result['first_rows']=len(app.list.get_children())
result['refine_ms']=paint(lambda:search('suite program 51'))
assert [a.get_id() for a in app.rows]==['suite-51.desktop']
assert len(app.list.get_children())==1
paint(lambda:search('no-such-fixture'))
assert not app.rows
paint(lambda:search('suite program'))
until(lambda:len(app.list.get_children())==96)
assert [r.app.get_id() for r in app.list.get_children()]==[a.get_id() for a in app.rows]
launched=[]
app.launch=lambda a:launched.append(a.get_id())
app.entry.set_text('suite program 70')
app.launch_first()
assert launched==['suite-70.desktop']
close()
paint(app.activate)
assert app.entry.get_text()=='' and len(app.rows)==6
result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
result['affinity']=sorted(os.sched_getaffinity(0))
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':')[-1].lstrip('/')
for k in ('memory.max','memory.swap.max','memory.peak'):
    if (cg/k).exists():result[k]=(cg/k).read_text().strip()
app.window.destroy()
print(json.dumps(result),flush=True)
