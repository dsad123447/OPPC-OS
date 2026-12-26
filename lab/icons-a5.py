"""Run in a disposable HOME after installing the desktop tools."""
import hashlib,os,sys
from pathlib import Path
assert str(Path.home()).startswith("/tmp/")
sys.path.insert(0,"/usr/lib/lad")
import desktop_tools as dt
folder=Path.home()/"Desktop"
folder.mkdir()
source=Path("/usr/share/applications/oppc-home.desktop")
token=hashlib.sha256(os.fsencode(source.resolve())).hexdigest()
dt.save(dt.STATE/"links"/token,str(source.resolve()))
path=folder/"Этот компьютер.oppc"
body="OPPC1 "+token+"\n"
path.write_text(body)
target=path.with_suffix(".desktop")
target.write_text("custom")
dt.migrate_link(path)
assert target.read_text()=="custom" and path.read_text()==body
target.unlink()
dt.migrate_link(path)
assert not path.exists() and target.is_file() and os.access(target,os.X_OK)
assert (dt.STATE/"shortcuts-backup-a5"/token/path.name).read_text()==body
assert "oppc-home.svg" in target.read_text()
assert Path(dt.link_app(target).get_filename())==source
new=dt.desktop_shortcut(source,folder,path.stem)
assert new!=target and new.read_bytes()==target.read_bytes()
path.write_text("user data")
try:dt.migrate_link(path)
except ValueError:pass
assert path.read_text()=="user data"
print("Icon migration, backup, conflict and custom data OK")
