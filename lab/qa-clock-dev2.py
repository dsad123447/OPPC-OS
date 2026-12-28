"""Exercise the clock dialog without GTK, admin commands or host clock changes."""
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

USR = Path(__file__).resolve().parents[1] / "source/desktop/usr"
regions, glib = Mock(), Mock()
modules = {
    "gi": Mock(), "gi.repository": Mock(GLib=glib), "visual": Mock(),
    "oppc_i18n": Mock(t=lambda ru, en, zh: en, LANGUAGE="en"), "regions": regions,
}
with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()), \
        patch.object(subprocess, "Popen") as launch:
    dialog = runpy.run_path(str(USR / "bin/oppc-clock"))
    panel, status = dialog["panel"], dialog["status"]
    panel.zone.get_active_id.return_value = None
    dialog["save"]()
    launch.assert_not_called()
    status.set_text.assert_called_once_with("Select a time zone.")
    status.set_text.reset_mock()
    panel.zone.get_active_id.return_value = regions.current.return_value = "Asia/Kathmandu"
    launch.side_effect = OSError("missing")
    dialog["save"]()
    panel.set_sensitive.assert_not_called()
    status.set_text.assert_called_once()
    glib.timeout_add.assert_not_called()
    launch.side_effect = None
    for code, current, success in ((1, "Asia/Kathmandu", False), (0, "Etc/UTC", False),
                                   (0, "Asia/Kathmandu", True)):
        regions.current.return_value = current
        launch.return_value = Mock(returncode=code)
        launch.return_value.poll.side_effect = [None, code]
        dialog["save"]()
        launch.assert_called_with(["oppc-admin", "clock", "Asia/Kathmandu"])
        poll = glib.timeout_add.call_args.args[1]
        assert poll() is True
        panel.set_sensitive.assert_called_with(False)
        assert poll() is False
        panel.set_sensitive.assert_called_with(True)
        assert status.set_text.call_args.args[0].startswith("Sync requested") == success
print("PASS clock dialog: launch failure, retry, polling and zone verification")
