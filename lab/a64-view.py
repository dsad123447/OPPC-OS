#!/usr/bin/env python3
"""Show the RGB output of the bundled AArch64 shared-library test."""
import subprocess
from pathlib import Path
import sys
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, GdkPixbuf

root = Path(__file__).resolve().parent
cmd = [str(root/"oppc-a64"), "--rgb", "--lib", str(root/"libpixels.so"), str(root/"window.elf")]
try:
    result = subprocess.run(cmd, capture_output=True, timeout=40, check=True)
except subprocess.CalledProcessError as err:
    sys.exit(err.stderr.decode(errors="replace"))
if len(result.stdout) != 128*80*3:
    sys.exit("Invalid frame size")
pixels = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(result.stdout),
    GdkPixbuf.Colorspace.RGB, False, 8, 128, 80, 128*3)
window = Gtk.Window(title="OPPC A64   /   128 × 80 RGB   /   libpixels.so")
window.connect("destroy", Gtk.main_quit)
window.add(Gtk.Image.new_from_pixbuf(pixels.scale_simple(640, 400, GdkPixbuf.InterpType.NEAREST)))
window.show_all()
if "--test" in sys.argv:
    GLib.timeout_add(500, Gtk.main_quit)
Gtk.main()
