"""Offline test suite. Run from repo root in a disposable Debian VM."""
import os,sys,runpy,tempfile,subprocess as sp,time
from pathlib import Path
from unittest.mock import patch
base=Path(__file__).resolve().parents[1]
src=base/'source/desktop/usr'
sys.path.insert(0,str(src/'lib/lad'))
import bridge,store
host=base/'out/host-bridge'
bridge.NATIVE=host
assert host.is_file()
def check(file,arch):
    assert bridge.target(file)==bridge.python_target(file)==arch
    assert sp.check_output([host,file],text=True).strip()==arch
with tempfile.TemporaryDirectory() as d:
    file=Path(d)/'тест 1'
    for machine,kind,flags,arch in [(40,1,4,'armhf'),(40,1,2,'armel'),(183,2,0,'arm64'),(3,1,0,'i386'),(62,2,0,'amd64'),(243,2,0,'riscv64')]:
        data=bytearray(64)
        data[:7]=b'\x7fELF'+bytes([kind,1,1])
        data[16]=2;data[18]=machine;data[37]=flags
        file.write_bytes(data);check(file,arch)
    for machine,arch in [(332,'windows-i386'),(34404,'windows-amd64'),(43620,'windows-arm64')]:
        file.write_bytes(b'MZ'+bytes(58)+bytes([64,0,0,0])+b'PE\0\0'+machine.to_bytes(2,'little')+bytes(18))
        check(file,arch)
    for s in [b'',b'MZ',b'\x7fELF',b'MZ'+bytes(62),b'!<arch>\n',b'a'*256]:
        file.write_bytes(s)
        assert sp.call([host,file],stderr=sp.DEVNULL)==2
        try:bridge.target(file)
        except (ValueError,KeyError,sp.SubprocessError):pass
        else:raise AssertionError(s)
    with patch.object(bridge,'NATIVE',Path(d)/'missing'):
        assert bridge.target(Path('/bin/ls'))=='amd64'
    for p in ('../bad','lad-desktop','galculator;id','-f',''):
        try:store.transaction('store',p,'1')
        except ValueError:pass
        else:raise AssertionError(p)
    hello=base/'hello13.deb'
    steam=base/'steam.deb'
    check(hello,'armhf');check(steam,'amd64')
    deb=runpy.run_path(str(src/'bin/oppc-deb'))
    file=Path(d)/'Русская папка с пробелами.DEB';file.write_bytes(hello.read_bytes())
    real=sp.check_output
    def fake(args,**kw):
        if args[0]=='dpkg':return 'armhf'
        return real(args,**kw)
    for package,expected in [(file,"hello"),(steam,"steam-launcher")]:
        with patch.object(sys,"argv",["oppc-deb",str(package)]),patch.object(sp,"check_output",fake),patch.object(sp,"call",return_value=1) as pop:
            deb['main']()
            assert pop.call_count==1 and expected in str(pop.call_args),pop.call_args
            assert ('--ok-label=OPPC Store' in str(pop.call_args))==(package==steam)
    elf=bytearray(Path('/tmp/hello86').read_bytes())
    assert sp.check_output([host,'tiny86','/tmp/hello86'])==sp.check_output(['qemu-i386','/tmp/hello86'])
    pos=elf.index(b'\xb8\x04\0\0\0')
    for code in (b'\xeb\xfe',b'\xcd\x80',b'\xff'):
        elf[pos:pos+len(code)]=code;file.write_bytes(elf)
        assert sp.call([host,'tiny86',file],timeout=2)==125
print('BRIDGE_OK + tiny86 + DEB/Steam + cancellation',flush=True)
if '--gui' not in sys.argv:sys.exit()
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gtk,Gdk
Window=runpy.run_path(str(src/'bin/oppc-store'),run_name='StoreTest')['Window']
def settle():
    deadline=time.monotonic()+120
    while True:
        while Gtk.events_pending():Gtk.main_iteration()
        time.sleep(.02)
        if not w.busy:break
        assert time.monotonic()<deadline
w=Window();w.show_all();settle()
assert not w.list.get_children(),w.message.get_text()
assert set(store.CATALOG).issubset(w.available),w.message.get_text()
w.preview.set_active(True);settle()
assert len(w.list.get_children())==10 and w.get_size()[0]<=800 and w.get_size()[1]<=480
g=w.get_window()
Gdk.pixbuf_get_from_window(g,0,0,g.get_width(),g.get_height()).savev('/tmp/store-'+os.environ['LANGUAGE']+'.png','png',[],[])
w.search.set_text('geany');w.draw_list();assert len(w.list.get_children())==2
print('STORE_OK',w.get_size(),w.available,flush=True)
if os.environ['LANGUAGE']=='ru':
    w.confirm=lambda _:False
    w.review('galculator',w.available['galculator'],False);settle()
    print(w.message.get_text(),flush=True)
    assert 'MiB' in w.message.get_text()
