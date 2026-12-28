"""Exercise GPIO callbacks without GTK, device discovery or real libgpiod."""
import runpy
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

BIN = Path(__file__).resolve().parents[1] / "source/desktop/usr/bin"
gtk = Mock(Window=object)
gpiod = MagicMock()
modules = {
    "gi": Mock(), "gi.repository": Mock(Gtk=gtk), "visual": Mock(),
    "oppc_i18n": Mock(t=lambda ru, en, zh: en),
    "gpiod": gpiod, "gpiod.line": Mock(Value=int),
}
with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()):
    Panel = runpy.run_path(str(BIN / "oppc-gpio"))["Panel"]

panel = Panel.__new__(Panel)
panel.view, panel.chip, panel.refresh, panel.msg = (Mock() for _ in range(4))
panel.buttons = [Mock() for _ in range(4)]
panel.req = None
panel.path = "/dev/gpiochip0"
panel.model = [[3, "free", "IN", "", False], [4, "busy", "IN", "other", True]]
selected = panel.view.get_selection.return_value.get_selected
selected.return_value = (panel.model, 1)
panel.read()
panel.write(1)
gtk.MessageDialog.assert_not_called()
selected.return_value = (panel.model, 0)
dialog = gtk.MessageDialog.return_value
dialog.run.return_value = gtk.ResponseType.CANCEL
panel.write(1)
gpiod.request_lines.assert_not_called()
reader = gpiod.request_lines.return_value
reader.__enter__.return_value.get_value.return_value.value = 1
panel.read()
reader.__enter__.return_value.get_value.assert_called_once_with(3)
reader.__exit__.assert_called_once()
assert panel.req is None and panel.msg.set_text.call_args.args[0].endswith("1")
gpiod.request_lines.reset_mock(return_value=True)
dialog.run.return_value = gtk.ResponseType.OK
panel.write(1)
request = gpiod.request_lines.return_value
assert panel.req is request
panel.chip.set_sensitive.assert_called_with(False)
panel.read()
panel.write(0)
gpiod.request_lines.assert_called_once()
request.set_value.assert_called_once_with(3, 0)

with patch.object(panel, "load") as reload_lines:
    panel.release()
    request.release.assert_called_once()
    assert panel.req is None
    reload_lines.assert_called_once()
panel.write(1)
request.release.reset_mock()

# A failed release must allow retry, and must never strand a windowless main loop.
request.release.side_effect = OSError("release failed")
panel.release()
panel.msg.set_text.assert_called_with("release failed")
assert panel.req is request
gtk.main_level.return_value = 1
with patch.object(sys, "stderr") as err:
    panel.stop()
    err.write.assert_any_call("release failed")
gtk.main_quit.assert_called_once()
assert request.release.call_count == 2
print("PASS GPIO busy line, cancellation, read, output lock, toggle, release and shutdown on failure")
