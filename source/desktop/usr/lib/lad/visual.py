import os
from gi.repository import Gtk,GdkPixbuf,GLib
def style(window):
    if os.getenv("OPPC_REDUCE_MOTION")=="1":
        window.get_settings().set_property("gtk-enable-animations",False)
    window.set_name("oppc")
    try:
        window.set_icon(GdkPixbuf.Pixbuf.new_from_file_at_scale("/usr/share/lad/oppc.svg",48,48,True))
    except GLib.Error:pass
    if "dark" not in os.getenv("GTK_THEME","").lower():return
    css=Gtk.CssProvider()
    css.load_from_path("/usr/share/lad/desktop.css")
    Gtk.StyleContext.add_provider_for_screen(window.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
def title(text):
    row=Gtk.Box(spacing=10)
    try:row.add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale("/usr/share/lad/oppc.svg",34,34,True)))
    except GLib.Error:pass
    caption=Gtk.Label(xalign=0)
    caption.set_markup('<span size="large" weight="bold">'+GLib.markup_escape_text(text)+'</span>')
    row.pack_start(caption,True,True,0)
    row.pack_end(Gtk.Label(label="OPPC   /   v0.2.7 Alpha"),False,False,0)
    return row
