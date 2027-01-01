#!/usr/bin/python3
"""Check all three Rust methods under dbus-run-session with a stub GTK peer."""
import os,subprocess,sys,time
from gi.repository import Gio,GLib
assert os.environ.get("OPPC_TEST_SESSION")=="1"
bus=Gio.bus_get_sync(Gio.BusType.SESSION)
reply=bus.call_sync("org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus","RequestName",
    GLib.Variant("(su)",("org.oppc.Widgets",4)),GLib.VariantType.new("(u)"),0,5000,None)
assert reply.unpack()==(1,)
commands=["Start","Files","Settings"]
xml='<node><interface name="org.oppc.Shell1">'+''.join('<method name="'+n+'"/>' for n in commands)+'</interface></node>'
info=Gio.DBusNodeInfo.new_for_xml(xml)
seen=[]
def opened(conn,sender,path,iface,method,args,reply):
    seen.append(method)
    reply.return_value(None)
bus.register_object("/org/oppc/Shell1",info.interfaces[0],opened,None,None)
ctx=GLib.MainContext.default()
for c in commands:
    process=subprocess.Popen([*sys.argv[1:],c.lower()])
    limit=time.monotonic()+35
    while process.poll() is None:
        if time.monotonic()>limit:
            process.kill()
            raise TimeoutError(c)
        if not ctx.iteration(False):time.sleep(.005)
    assert process.returncode==0
assert seen==commands,seen
print("ACTIVATION_OK",seen)
