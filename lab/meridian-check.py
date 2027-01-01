#!/usr/bin/python3
"""Run under Xvfb + dbus-run-session against a staged OPPC usr directory."""
import os,sys,time,tempfile,statistics,json
from pathlib import Path
from unittest.mock import patch

user=tempfile.TemporaryDirectory()
home=Path(user.name)
usr=Path(sys.argv[1]).resolve()
os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),
    XDG_CACHE_HOME=str(home/'.cache'),LANGUAGE='en',NO_AT_BRIDGE='1',
    XDG_DATA_HOME=str(home/'.local/share'),XDG_DATA_DIRS=f'{usr}/share:/usr/share',
    GTK_THEME="Adwaita:dark",PATH=f'{usr}/bin:'+os.environ['PATH'])
sys.path.insert(0,str(usr/'lib/lad'))
import desktop_tools as d
d.SHARE=usr/'share/lad'
def load(rel):
    src=(usr/rel).read_text().replace('/usr/lib/lad',str(usr/'lib/lad')).replace('/usr/share/lad',str(usr/'share/lad'))
    namespace={'__name__':'test'}
    exec(compile(src,rel,'exec'),namespace)
    return namespace
explorer=load('bin/oppc-home')
# Isolate sidebar work from asynchronous disk and directory scanning.
Explorer=explorer['Explorer']
with patch.object(Explorer,'thread',lambda *args:None):
    win=Explorer()
    assert win.model is None and not hasattr(win,"tree")
    win.go(explorer["DISKS"])
    assert win.model is None
    win.go(str(home))
    model=win.model
    assert model is not None and win.view_stack.get_visible_child_name()=="list"
    win.search.set_text("missing-file")
    win.refilter()
    win.new_tab(explorer["PC"])
    win.close_tab(win.history)
    assert win.model is model and not win.query and not win.search.get_text()
    assert win.path==str(home)
    print("BROWSER_LAZY_OK",flush=True)
    win.folders=[('/tmp/'+str(n),'folder','Folder '+str(n)) for n in range(6)]
    win.cards=[dict(name='root',mountpoint='/',hot=False,fsavail=100)]
    win.sidebar()
    sample=[]
    for n in range(24):
        win.history.visit('/tmp/'+str(n%6))
        before=time.perf_counter()
        win.sidebar()
        sample.append((time.perf_counter()-before)*1000)
    print(json.dumps(dict(sidebar_median_ms=round(statistics.median(sample),3),steps=len(sample))),flush=True)
    if not hasattr(d,'panel_layout'):sys.exit(0)
    rows=win.side.get_children()
    assert sum(w.get_name()=='active' for w in rows)==1
    win.cards[0]['fsavail']=77
    win.sidebar()
    assert rows==win.side.get_children()
    win.pin('/tmp/favorite')
    assert '/tmp/favorite' in [name for name,w in win.place_buttons]
    win.cards.append(dict(name='usb',mountpoint='/media/user/usb',hot=True))
    win.sidebar()
    assert '/media/user/usb' in [name for name,w in win.place_buttons]
    win.cards.pop()
    win.sidebar()
    assert '/media/user/usb' not in [name for name,w in win.place_buttons]
    win.pin('/tmp/favorite')
    assert '/tmp/favorite' not in [name for name,w in win.place_buttons]
    print('PLACES_OK',flush=True)
session=load('lib/lad/session-desktop')
session['setup_files']()
profile=d.CONFIG/'pcmanfm/lad/desktop-items-0.conf'
assert d.panel_layout()=='meridian' and 'Meridian.svg' in profile.read_text()
profile.write_text('custom wallpaper')
d.set_layout('classic')
entry=usr/'share/applications/oppc-home.desktop'
d.modify_panel(entry)
assert 'bottom center horizontal' in d.PANEL.read_text()
session['setup_files']()
assert profile.read_text()=='custom wallpaper'
assert d.panel_layout()=='classic' and d.panel_pins()==[str(entry)]
d.set_layout('meridian')
assert 'center left vertical' in d.PANEL.read_text()
assert 'panel-launchers' in d.PANEL.read_text()
d.modify_panel(entry,remove=True)
assert 'panel-launchers' not in d.PANEL.read_text()
print("LAYOUT_MIGRATION_OK",flush=True)
start=load('bin/lad-start')
app=start['Start']()
assert app.register() and not app.get_is_remote()
app.activate()
w=app.window
app.switch(None,1)
app.dismiss()
assert not app.batch
app.apps_changed()
assert app.dirty
start["PINS"].write_text('["oppc-terminal.desktop"]')
app.activate()
assert app.window==w and not app.dirty and app.entry.get_text()==''
assert [x.get_id() for x in app.rows]==['oppc-terminal.desktop']
app.toggle_pin(None,'oppc-store.desktop')
assert len(app.rows)==2
app.entry.set_text('task')
app.entry.set_text('oppc-terminal')
ctx=start['GLib'].MainContext.default()
deadline=time.monotonic()+3
while app.query_timer and time.monotonic()<deadline:ctx.iteration(False)
assert not app.query_timer and app.rows and app.rows[0].get_id()=='oppc-terminal.desktop'
for query in ("файлы","Проводник","FILES","Explorer","文件管理器"):
    app.entry.set_text(query)
    app.refresh()
    assert "oppc-home.desktop" in [a.get_id() for a in app.rows],query
print("FILES_ALIASES_OK",flush=True)
app.window.destroy()
assert not app.expiry and not app.query_timer and not app.batch
print('MENUS_OK',flush=True)
