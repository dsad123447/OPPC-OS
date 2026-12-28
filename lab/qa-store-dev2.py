"""Exercise OPPC Store filtering without GTK, dpkg or a network."""
import runpy
import sys
from pathlib import Path
from unittest.mock import Mock, patch

usr = Path(__file__).resolve().parents[1] / "source/desktop/usr"
sys.path.insert(0, str(usr / "lib/lad"))
import store

gtk = Mock(Window=object)
modules = {key: Mock() for key in ("gi", "grp", "desktop_tools", "visual", "update_window")}
modules["gi.repository"] = Mock(Gtk=gtk)
with patch.dict(sys.modules, modules):
    Window = runpy.run_path(str(usr / "bin/oppc-store"))["Window"]

w = Window.__new__(Window)
w.arch, w.model = "armhf", "Orange Pi PC"
w.available, w.current = {}, {"geany": "1.38"}
w.list, w.message, w.button = Mock(), Mock(), Mock()
w.list.get_children.return_value = []
w.search, w.category, w.preview = Mock(), Mock(), Mock()
w.preview.get_active.return_value = False


def results(text, category=None):
    gtk.Label.reset_mock()
    w.search.get_text.return_value = text
    w.category.get_active.return_value = bool(category)
    w.category.get_active_text.return_value = category
    w.draw_list()
    return [call.kwargs["label"].split("·")[0].strip() for call in gtk.Label.call_args_list]


w.busy = False
# oppc-deb passes this exact package name to --find on armhf.
assert results("steam-launcher") == ["Steam"]
assert results("халф лайф", store.GAMES) == ["Half-Life"]
w.message.reset_mock()
w.busy = True
assert results("mindastry") == ["Mindustry"]
assert results("  GEANY  ", store.TOOLS) == ["Geany"]
assert results("geany", store.GAMES) == []
w.message.set_text.assert_not_called()
print("OK: Steam DEB handoff, game aliases, search and categories during background work")
