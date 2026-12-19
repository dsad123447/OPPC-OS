"""Run against a staged package with a temporary XDG home."""
import os,runpy,sys
from pathlib import Path
from unittest.mock import patch
from gi.repository import Gio
base=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(base/'usr/lib/lad'))
mime='application/vnd.debian.binary-package'
cfg=Path(os.environ['XDG_CONFIG_HOME'])
assert str(cfg).startswith('/tmp/') and not (cfg/'mimeapps.list').exists()
cfg.mkdir(parents=True,exist_ok=True)
def handler():return Gio.AppInfo.get_default_for_type(mime,False).get_id()
assert handler()=='oppc-deb.desktop',handler()
Gio.DesktopAppInfo.new('xarchiver.desktop').set_as_default_for_type(mime)
assert handler()=='xarchiver.desktop',handler()
with patch('subprocess.call',return_value=0):
    runpy.run_path(str(base/'usr/bin/oppc-deb'))['restore']()
assert handler()=='oppc-deb.desktop'
print('MIME_OK',handler())
