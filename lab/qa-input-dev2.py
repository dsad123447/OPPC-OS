"""Exercise language fallback and diagnostics without a live GTK session."""
import os
import runpy
import sys
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

LIB = Path(__file__).resolve().parents[1] / "source/desktop/usr/lib/lad"
env = {"XDG_CONFIG_HOME": "mock", "LANGUAGE": "de_DE:zh_CN:en", "LANG": "en_US.UTF-8"}
with patch.dict(os.environ, env, clear=True), patch.object(Path, "is_file", return_value=False):
    ui = runpy.run_path(str(LIB / "oppc_i18n.py"))
    assert ui["t"]("ru", "en", "zh") == "zh"
    os.environ["LANGUAGE"] = "de:fr"
    assert ui["selected"]() == "en"
    os.environ["LC_MESSAGES"] = "zh_CN.UTF-8"
    assert ui["selected"]() == "zh"
    os.environ["LC_ALL"] = "en_US.UTF-8"
    assert ui["selected"]() == "en"
    with patch.object(Path, "is_file", return_value=True), patch.object(Path, "open", mock_open(read_data="ru\n")):
        assert ui["selected"]() == "ru"
    with patch.dict(os.environ, {"XDG_CONFIG_HOME": "mock"}, clear=True):
        assert ui["selected"]() == "ru"

repo, window, stack = Mock(), Mock(), Mock()
repo.Gtk.Label.side_effect = lambda **kwargs: Mock()
with patch.dict(sys.modules, {"gi": Mock(), "gi.repository": repo}):
    InputAssist = runpy.run_path(str(LIB / "input_assist.py"))["InputAssist"]
stack.get_visible_child_name.return_value = "wizard"
assist = InputAssist(window, stack, ui["t"], lambda: True)
assist.seat.get_slaves.return_value = [Mock(get_name=lambda: "USB Mouse"), Mock(get_name=lambda: "XTEST pointer")]
keys = repo.Gdk
assert assist.key(Mock(keyval=keys.KEY_F2)) is True
assist.devices.set_text.assert_called_once_with("X11 指针设备 · 1")
stack.set_visible_child_name.assert_called_once_with("input")
stack.get_visible_child_name.return_value = "input"
assert assist.key(Mock(keyval=keys.KEY_Tab)) is None
assert assist.key(Mock(keyval=keys.KEY_Return)) is None
for button in (1, 3, 2):
    assist.pressed(None, Mock(type=keys.EventType.BUTTON_PRESS, button=button))
assert assist.counts == [1, 1]
assert assist.key(Mock(keyval=keys.KEY_Escape)) is True
stack.set_visible_child_name.assert_called_with("wizard")
window.get_focus.return_value.grab_focus.assert_called_once_with()
print("PASS language fallback, input diagnostics, click counts and focus restoration")
