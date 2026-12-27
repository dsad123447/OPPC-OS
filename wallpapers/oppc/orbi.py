#!/usr/bin/env python3
"""Orbi / OPPC OS — optional, per-session PCManFM 1.4 X11 wallpaper."""
import configparser
import ctypes as C
import fcntl
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WALL = HERE.parent / "Orbi.png"
PROFILE = Path(os.getenv("XDG_CONFIG_HOME", Path.home()/".config"))/"pcmanfm/lad/desktop-items-0.conf"
X = C.CDLL("libX11.so.6")
CA = C.CDLL("libcairo.so.2")
P, I, U, L, D = C.c_void_p, C.c_int, C.c_uint, C.c_ulong, C.c_double


def bind(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, args
    return f


class Expose(C.Structure):
    _fields_ = [("type", I), ("serial", L), ("sent", I), ("display", P),
                ("window", L), ("x", I), ("y", I), ("w", I), ("h", I),
                ("count", I), ("padding", L * 24)]


display = bind(X, "XOpenDisplay", P, C.c_char_p)(None)
if not display:
    sys.exit("Run this from the OPPC X11 session.")
screen = bind(X, "XDefaultScreen", I, P)(display)
root = bind(X, "XRootWindow", L, P, I)(display, screen)
visual = bind(X, "XDefaultVisual", P, P, I)(display, screen)
atom = bind(X, "XInternAtom", L, P, C.c_char_p, I)
prop = bind(X, "XGetWindowProperty", I, P, L, L, C.c_long, C.c_long, I, L, P, P, P, P, P)
free = bind(X, "XFree", I, P)
geo = bind(X, "XGetGeometry", I, P, L, P, P, P, P, P, P, P)
send = bind(X, "XSendEvent", I, P, L, I, C.c_long, P)
flush = bind(X, "XFlush", I, P)
atoms = {name: atom(display, name.encode(), 0) for name in (
    "_NET_CLIENT_LIST_STACKING", "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP",
    "WM_CLASS", "_XROOTPMAP_ID", "_NET_ACTIVE_WINDOW", "_NET_WM_STATE",
    "_NET_WM_STATE_FULLSCREEN", "_NET_WM_STATE_MAXIMIZED_VERT", "_NET_WM_STATE_MAXIMIZED_HORZ")}

# A disappearing application window must not terminate the animation.
@C.CFUNCTYPE(I, P, P)
def x_error(dpy, error):
    return 0


bind(X, "XSetErrorHandler", P, P)(x_error)


def get(win, name):
    typ, fmt, n, left, data = L(), I(), L(), L(), P()
    if not win or prop(display, win, atoms[name], 0, 2048, 0, 0, C.byref(typ),
                       C.byref(fmt), C.byref(n), C.byref(left), C.byref(data)) or not data.value:
        return ()
    try:
        if fmt.value == 32:
            return tuple(C.cast(data, C.POINTER(L))[:n.value])
        if fmt.value == 8:
            return C.string_at(data, n.value)
        return ()
    finally:
        free(data)


def size(drawable):
    rr, x, y, w, h, border, depth = L(), I(), I(), U(), U(), U(), U()
    if geo(display, drawable, *map(C.byref, (rr, x, y, w, h, border, depth))):
        return w.value, h.value, depth.value


def paused():
    active = get(root, "_NET_ACTIVE_WINDOW")
    if not active:
        return False
    flags = get(active[0], "_NET_WM_STATE")
    return (atoms["_NET_WM_STATE_FULLSCREEN"] in flags or
            (atoms["_NET_WM_STATE_MAXIMIZED_VERT"] in flags and
             atoms["_NET_WM_STATE_MAXIMIZED_HORZ"] in flags))


def selected():
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.read(PROFILE, encoding="utf-8")
    return (cfg.get("*", "wallpaper", fallback="") == str(WALL)
            and cfg.get("*", "wallpaper_mode", fallback="") == "crop")


def cairo(name, *args, result=None):
    return bind(CA, "cairo_" + name, result, *args)


surface = cairo("surface_create_similar", P, I, I, I, result=P)
load = cairo("image_surface_create_from_png", C.c_char_p, result=P)
status = cairo("surface_status", P, result=I)
create = cairo("create", P, result=P)
destroy = cairo("destroy", P)
paint = cairo("paint", P)
source = cairo("set_source_surface", P, P, D, D)
move = cairo("translate", P, D, D)
scale = cairo("scale", P, D, D)
rotate = cairo("rotate", P, D)
clip = cairo("clip", P)
rect = cairo("rectangle", P, D, D, D, D)
color = cairo("set_source_rgba", P, D, D, D, D)
fill = cairo("fill", P)
sync = cairo("surface_flush", P)
xsurface = cairo("xlib_surface_create", P, L, P, I, I, result=P)
stop = False


def halt(*args):
    global stop
    stop = True


def run():
    if os.getuid() == 0:
        sys.exit("Run as your desktop user, without sudo.")
    # Only the PCManFM desktop on a single screen with the OPPC profile.
    clients = get(root, "_NET_CLIENT_LIST_STACKING")
    desktops = [win for win in clients if atoms["_NET_WM_WINDOW_TYPE_DESKTOP"]
                in get(win, "_NET_WM_WINDOW_TYPE") and
                get(win, "WM_CLASS") == b"pcmanfm\0Pcmanfm\0"]
    if len(desktops) != 1 or size(desktops[0]) != size(root) or not PROFILE.exists():
        sys.exit("Requires one OPPC PCManFM desktop (lad, X11).")
    w, h, depth = size(root)
    if not 1.55 <= w/h <= 1.9 or depth != 24:
        sys.exit("Use the static PNG on this display. Live mode needs a 16:9 or 16:10 screen at 24-bit depth.")
    lock = (Path(os.getenv("XDG_RUNTIME_DIR", PROFILE.parent))/"oppc-orbi.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Orbi is already running.")
    if not WALL.is_file():
        sys.exit("Keep Orbi.png next to the oppc directory.")
    bg, eyes, blink = [load(os.fsencode(HERE / n)) for n in ("sky.png", "orbi-open.png", "orbi-blink.png")]
    if any(status(image) for image in (bg, eyes, blink)):
        sys.exit("Please extract all three Orbi sprites.")
    old = get(root, "_XROOTPMAP_ID")
    same = selected()
    if not same:
        subprocess.run(["pcmanfm", "--profile=lad", "--wallpaper-mode=crop", "--set-wallpaper", str(WALL)],
                       check=True, timeout=12)
    prev = None
    for i in range(60):
        time.sleep(.15)
        pm = get(root, "_XROOTPMAP_ID")
        if pm and pm == prev and (same or pm != old) and selected() and size(pm[0]) == (w, h, depth):
            break
        prev = pm
    else:
        sys.exit("Wallpaper changed or not ready. Static mode only.")

    # PCManFM paints the X root pixmap first and draws its icons on top.
    # Only repaint the region around Orbi. No overlay windows or input grabs.
    k = max(w/1920, h/1080)
    x = round((w-1920*k)/2+1106*k)
    y = round((h-1080*k)/2+226*k)
    width, height = round(420*k), round(464*k)
    target = xsurface(display, pm[0], visual, w, h)
    # Keep both the scratch frame and sprites at display resolution on X.
    # No PNG decoding, rotation or full-frame uploads in the animation loop.
    rgb, rgba = 0x1000, 0x3000
    original, frame = [surface(target, rgb, width, height) for _ in range(2)]
    if any(status(obj) for obj in (target, original, frame)):
        sys.exit("Drawing area unavailable.")
    backup = create(original)
    source(backup, target, -x, -y)
    paint(backup)
    destroy(backup)
    out, ctx = create(target), create(frame)
    rect(out, x, y, width, height)
    clip(out)
    def prepare(image, sprite):
        tile = surface(target, rgba if sprite else rgb, width, height)
        if status(tile):
            sys.exit("Not enough memory to prepare animation.")
        brush = create(tile)
        scale(brush, width/420, height/464)
        if sprite:
            move(brush, 210, 232)
            rotate(brush, .25)
            move(brush, -211, -231)
        source(brush, image, 0, 0)
        paint(brush)
        destroy(brush)
        return tile

    bg, eyes, blink = prepare(bg, False), prepare(eyes, True), prepare(blink, True)
    notice = Expose(12, 0, 1, display, desktops[0], x, y, width, height, 0)

    def present(image):
        source(out, image, x, y)
        paint(out)
        sync(target)
        send(display, desktops[0], 0, 1 << 15, C.byref(notice))
        flush(display)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, halt)
    print("Orbi • 8 FPS • Ctrl+C to freeze / Ctrl+C для остановки / Ctrl+C 停止", flush=True)
    t0 = check = time.monotonic()
    hidden = False
    try:
        while not stop and get(root, "_XROOTPMAP_ID") == pm:
            now = time.monotonic()
            if now >= check:
                if size(root) != (w, h, depth) or not selected() or desktops[0] not in get(root, "_NET_CLIENT_LIST_STACKING"):
                    break
                hidden, check = paused(), now + .75
            if hidden:
                time.sleep(.75)
                continue
            t = (now-t0)*math.tau/24
            source(ctx, bg, 0, 0)
            paint(ctx)
            source(ctx, blink if abs(math.sin(1.5*t+.25)) < .044 else eyes,
                   round(13*k*math.cos(t)), round(k*(2-22*math.sin(2*t))))
            paint(ctx)
            for sx, sy, phase in [(55, 96, 0), (376, 285, 2), (303, 414, 5)]:
                l = .5+.5*math.sin(3*t+phase)
                r = round(k*(2+5*l))
                sx, sy = round(sx*k), round(sy*k)
                color(ctx, .91, .98, 1, .2+.63*l)
                rect(ctx, sx, sy-r, 1, 2*r)
                rect(ctx, sx-r, sy, 2*r, 1)
                fill(ctx)
            present(frame)
            time.sleep(max(.01, now + .125 - time.monotonic()))
    finally:
        if get(root, "_XROOTPMAP_ID") == pm:
            present(original)


if __name__ == "__main__":
    run()
