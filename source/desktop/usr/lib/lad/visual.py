import os
from functools import lru_cache
from gi.repository import Gtk,GdkPixbuf,GLib

@lru_cache(maxsize=2)
def _logo(size):
    return GdkPixbuf.Pixbuf.new_from_file_at_scale("/usr/share/lad/oppc.svg",size,size,True)

def style(window):
    if os.getenv("OPPC_REDUCE_MOTION")=="1":
        window.get_settings().set_property("gtk-enable-animations",False)
    window.set_name("oppc")
    try:
        window.set_icon(_logo(48))
    except GLib.Error:pass
    from pathlib import Path
    if (Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"lad/cyberdeck").is_file():
        if not hasattr(style,"compact"):
            compact=Gtk.CssProvider()
            compact.load_from_path("/usr/share/lad/compact.css")
            Gtk.StyleContext.add_provider_for_screen(window.get_screen(),compact,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)
            style.compact=compact
        if isinstance(window,Gtk.Window):
            screen=window.get_screen()
            width,height=window.get_default_size()
            if width>0 and height>0:
                window.set_default_size(min(width,max(240,screen.get_width()-16)),min(height,max(160,screen.get_height()-60)))
    if "dark" not in os.getenv("GTK_THEME","").lower():return
    if hasattr(style,"css"):return
    css=Gtk.CssProvider()
    css.load_from_path("/usr/share/lad/desktop.css")
    Gtk.StyleContext.add_provider_for_screen(window.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    style.css=css
def title(text):
    row=Gtk.Box(spacing=10)
    try:row.add(Gtk.Image.new_from_pixbuf(_logo(34)))
    except GLib.Error:pass
    caption=Gtk.Label(xalign=0)
    caption.set_markup('<span size="large" weight="bold">'+GLib.markup_escape_text(text)+'</span>')
    row.pack_start(caption,True,True,0)
    row.pack_end(Gtk.Label(label="OPPC   /   v0.3.0 Alpha 6"),False,False,0)
    return row
