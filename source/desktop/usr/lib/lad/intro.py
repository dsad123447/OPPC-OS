import subprocess,time
from gi.repository import Gtk,Gdk,GdkPixbuf,GLib
def logo(size):
    return Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale("/usr/share/lad/oppc.svg",size,size,True))
def play():
    try:subprocess.Popen(["/usr/bin/aplay","-q","/usr/share/lad/orbit.wav"],stderr=subprocess.DEVNULL)
    except OSError:pass
def start(stack,page):
    splash=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16,halign=Gtk.Align.CENTER,valign=Gtk.Align.CENTER)
    splash.add(logo(112))
    name=Gtk.Label()
    name.set_markup('<span size="xx-large" foreground="#f0f7ff" weight="bold">OPPC OS</span>')
    splash.add(name)
    surface=Gtk.EventBox()
    surface.add(splash)
    surface.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.TOUCH_MASK)
    def skip(*_):
        if stack.get_visible_child_name()=="intro":
            stack.set_visible_child_name(page)
        return True
    surface.connect("button-press-event",skip)
    stack.add_named(surface,"intro")
    surface.show_all()
    stack.set_visible_child_name("intro")
    play()
    begin=time.monotonic()
    def fade():
        if stack.get_visible_child_name()!="intro":return False
        elapsed=time.monotonic()-begin
        splash.set_opacity(max(0,min(1,(1.15-elapsed)/.4)))
        if elapsed<1.15:return True
        stack.set_visible_child_name(page)
        return False
    GLib.timeout_add(50,fade)
