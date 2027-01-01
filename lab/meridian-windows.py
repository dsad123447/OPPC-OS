#!/usr/bin/python3
"""Measure shortcuts to the first painted client in an isolated Openbox + Xvfb session."""
import os, time, sys, json, statistics, ctypes as c
from pathlib import Path
assert os.environ.get("OPPC_XVFB_BENCH") == "1" and os.environ["DISPLAY"].startswith(":")
assert Path.home().parent == Path("/tmp")
import gi
gi.require_version("Gdk","3.0")
gi.require_version("GdkX11","3.0")
from gi.repository import Gdk, GdkX11, GLib

x=c.CDLL("libX11.so.6")
test=c.CDLL("libXtst.so.6")
P,I,L=c.c_void_p,c.c_int,c.c_ulong
def bind(func,result,*args):
    func.restype=result
    func.argtypes=args
    return func
d=bind(x.XOpenDisplay,P,c.c_char_p)(None)
assert d
keycode=bind(x.XKeysymToKeycode,c.c_ubyte,P,L)
press=bind(test.XTestFakeKeyEvent,I,P,I,I,L)
flush=bind(x.XFlush,I,P)
screen=Gdk.Screen.get_default()
name=bind(x.XInternAtom,L,P,c.c_char_p,I)(d,b"_NET_WM_NAME",0)
get=bind(x.XGetWindowProperty,I,P,L,L,c.c_long,c.c_long,I,L,P,P,P,P,P)
release=bind(x.XFree,I,P)
ignore=c.CFUNCTYPE(I,P,P)(lambda *_:0)
bind(x.XSetErrorHandler,P,P)(ignore)  # Window may close between stack and name queries.
def send(*keys):
    for state,seq in ((1,keys),(0,reversed(keys))):
        for key in seq:
            code=keycode(d,key)
            assert code and press(d,code,state,0)
    flush(d)

seen=set()
def client(title):
    for win in screen.get_window_stack() or []:
        atom,fmt,n,rest,buf=L(),I(),L(),L(),P()
        if get(d,win.get_xid(),name,0,128,0,0,*map(c.byref,(atom,fmt,n,rest,buf)))==0 and buf:
            data=c.string_at(buf,n.value)
            release(buf)
            if data not in seen:
                print("client",data.decode("utf8","replace"),win.get_width(),win.get_height(),flush=True)
                seen.add(data)
            if data.rstrip(b"\0")==title.encode():return win

def wait(title,opening):
    end=time.monotonic()+55
    while time.monotonic()<end:
        while GLib.MainContext.default().iteration(False):pass
        win=client(title)
        if opening and win:
            pix=Gdk.pixbuf_get_from_window(win,0,0,min(400,win.get_width()),min(166,win.get_height()))
            if pix and len(set(pix.get_pixels()[::17]))>24:return
        if not opening and not win:return
        time.sleep(.025)
    raise RuntimeError((title,opening,"timeout"))

ctrl,superkey,alt,esc,f4=0xffe3,0xffeb,0xffe9,0xff1b,0xffc1
cases=[("Пуск",(ctrl,esc)),("Проводник · OPPC",(superkey,ord("e"))),("Параметры",(superkey,ord("i")))]
if "--folders" in sys.argv:
    cases=[("Проводник · OPPC",None)]
    motion=bind(test.XTestFakeMotionEvent,I,P,I,I,I,L)
    click=bind(test.XTestFakeButtonEvent,I,P,I,I,L)
for title,combo in cases:
    times=[]
    for n in range(int(sys.argv[1])):
        if combo is None:
            tile=client("OPPC · Быстрые папки")
            assert tile is not None
            left,top=tile.get_origin()[-2:]
            assert motion(d,-1,left+tile.get_width()//8,top+tile.get_height()*2//3,0)
            flush(d)
            time.sleep(.15)
        start=time.monotonic()
        if combo is None:
            assert click(d,1,1,0) and click(d,1,0,0)
            flush(d)
        else:
            send(*combo)
        wait(title,True)
        times.append(round(1000*(time.monotonic()-start),1))
        print(title,n,times[-1],flush=True)
        time.sleep(1.2)
        send(*((esc,) if title=="Пуск" else (alt,f4)))
        wait(title,False)
        time.sleep(.7)
    print(json.dumps(dict(window=title,first=times[0],again=times[1:],median=statistics.median(times[1:])),ensure_ascii=False),flush=True)
print("WINDOWS_OK",flush=True)
