"""Exercise terminal launch paths without a display, subprocesses or user files."""
import os,runpy,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

script=Path(__file__).resolve().parents[1]/"source/desktop/usr/bin/oppc-terminal"
folder="/home/demo/Папка с пробелами & 目录 "
command=["/usr/lib/lad/terminal-here",folder]

def launch(args,expected,fail=False):
    repo=Mock()
    repo.GLib.Error=RuntimeError
    screen=repo.Gdk.Display.get_default().get_primary_monitor().get_workarea
    screen.return_value=SimpleNamespace(width=1280,height=800)
    term=repo.Vte.Terminal.return_value
    if fail:term.spawn_sync.side_effect=RuntimeError("Missing executable")
    def main():
        callbacks=dict(call.args for call in term.connect.call_args_list)
        callbacks["child-exited"](term,0)
    repo.Gtk.main.side_effect=main
    modules={"gi":Mock(),"gi.repository":repo,"oppc_i18n":SimpleNamespace(t=lambda ru,en,zh:en)}
    with patch.dict(sys.modules,modules),patch.object(sys,"argv",[str(script),*args]), \
            patch.object(sys,"path",sys.path.copy()),patch.object(Path,"home",return_value="/home/demo"), \
            patch.object(os.path,"isdir",side_effect=lambda path:path in (folder,"/home/demo")):
        try:runpy.run_path(str(script))
        except SystemExit as exc:assert exc.code==expected,(args,exc.code)
        else:raise AssertionError(args)
    return repo

for args in (["-T"],["--directory"],["-e"],["--directory","/gone"]):
    launch(args,2).Gtk.Window.assert_not_called()
for args,cwd,argv in ((["--directory",folder],folder,["/bin/bash"]),(["-e",*command],"/home/demo",command)):
    repo=launch(args,0)
    assert repo.Vte.Terminal.return_value.spawn_sync.call_args.args[1:3]==(cwd,argv)
    repo.Gtk.main.assert_called_once()
repo=launch(["-e","missing"],1,fail=True)
repo.Gtk.MessageDialog.return_value.run.assert_called_once()
repo.Gtk.main.assert_not_called()
print("TERMINAL_LAUNCH_OK")
