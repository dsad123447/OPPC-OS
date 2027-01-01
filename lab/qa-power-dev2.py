"""Check Start and power controls without GTK, system commands or user files."""
import json
import os
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

BIN = Path(__file__).resolve().parents[1] / "source/desktop/usr/bin"
class Application:
    pass

gtk = Mock(Application=Application, Window=object)
desktop = Mock()
modules = {
    "gi": Mock(), "gi.repository": Mock(Gtk=gtk), "desktop_tools": desktop,
    "lan": Mock(), "package_check": Mock(), "github_updates": Mock(),
    "oppc_i18n": Mock(t=lambda ru, en, zh: en, error_text=str),
}

with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()), \
        patch.object(Path, "exists", return_value=False):
    start = runpy.run_path(str(BIN / "lad-start"))
    updates = runpy.run_path(str(BIN / "oppc-updates"))
    for action in ("logout", "poweroff", "reboot", "suspend", "hibernate"):
        with patch.object(sys, "argv", ["lad-action", action]), \
                patch.object(subprocess, "run", return_value=Mock(returncode=1)) as ask, \
                patch.object(os, "execlp") as execute:
            runpy.run_path(str(BIN / "lad-action"))
            assert ask.call_args.args[0][:2] == ["zenity", "--question"]
            execute.assert_not_called()

menu = Mock()
Start = start["Start"]
command = next(cmd for _, icon, cmd in start["TOOLS"] if icon == "system-shutdown")
assert command == ["oppc-updates", "--power"]
with patch.object(subprocess, "Popen") as launch:
    launch.side_effect = OSError("missing")
    Start.tool(menu, None, command)
    menu.error.assert_called_once_with("missing")
    menu.dismiss.assert_not_called()
    menu.window.close.assert_not_called()
    launch.side_effect = None
    Start.tool(menu, None, command)
    launch.assert_called_with(command, start_new_session=True)
    launch.return_value.wait.assert_not_called()
    # A successful dispatch hides the warm menu until its expiry timer runs.
    menu.dismiss.assert_called_once_with()
    menu.window.close.assert_not_called()

# Leave the background probe pending. Basic controls must work immediately.
buttons = {}
def button(label):
    buttons[label] = Mock()
    return buttons[label]

gtk.Window = Mock()
gtk.Button.side_effect = button
with patch("threading.Thread") as thread, patch.object(subprocess, "Popen") as launch, \
        patch.object(subprocess, "check_output") as query:
    updates["power"]()
    thread.return_value.start.assert_called_once()
    query.assert_not_called()
    modules["github_updates"].check.assert_not_called()
    assert set(buttons) == {"Restart", "Shut down", "Sign out"}
    buttons["Restart"].connect.call_args.args[1](None)
    launch.assert_called_once_with(["lad-action", "reboot"])
    gtk.Window.return_value.destroy.assert_called_once()

menu.reset_mock()
menu.pins = ["a.desktop", "b.desktop", "a.desktop"]
with patch.dict(Start.toggle_pin.__globals__, PINS=Mock()):
    desktop.save.side_effect = OSError("disk full")
    Start.toggle_pin(menu, None, "a.desktop")
    assert menu.pins == ["a.desktop", "b.desktop", "a.desktop"]
    menu.error.assert_called_once_with("disk full")
    menu.refresh.assert_not_called()
    desktop.save.side_effect = None
    Start.toggle_pin(menu, None, "a.desktop")
    assert menu.pins == json.loads(desktop.save.call_args.args[1]) == ["b.desktop"]
    menu.refresh.assert_called_once()
    Start.toggle_pin(menu, None, "a.desktop")
    assert menu.pins == json.loads(desktop.save.call_args.args[1]) == ["b.desktop", "a.desktop"]
print("OK: power launch, pending probe, confirmation cancellation and pin save retry")
