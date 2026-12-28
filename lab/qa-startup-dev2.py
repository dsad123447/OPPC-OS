"""Exercise lad-session in a disposable profile with all desktop commands mocked."""
import shutil, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

sh = shutil.which("sh") or Path(shutil.which("git")).parents[1]/"usr/bin/sh.exe"
script = (Path(__file__).resolve().parents[1]/"source/desktop/usr/bin/lad-session").read_text()
script = script.replace('exec dbus-run-session -- "$0"', 'echo "dbus $GTK_THEME $LANG"; DBUS_SESSION_BUS_ADDRESS=mock; session; return')
script = script.replace('exec /usr/bin/oppc-welcome --first', 'echo welcome; return')
script = script.replace('exec nm-applet', ':')
for cmd, stub in {
    '/usr/lib/lad/openbox-config': 'prepare', '/usr/lib/lad/session-desktop': 'echo setup',
    '/usr/bin/oppc-notify': 'echo notify', '/usr/bin/lxpolkit': ':',
    'xdg-user-dirs-update': ':', 'xdg-user-dir DOWNLOAD': ':',
}.items():
    script = script.replace(cmd, stub)
stubs = """
PATH=/nonexistent HOME=home XDG_CONFIG_HOME='custom profile' XDG_RUNTIME_DIR=''
DBUS_SESSION_BUS_ADDRESS=$1 keys=''
exec 3>&1
id() { echo "$user"; }
cat() { IFS= read -r line < "$1" && echo "$line"; }
xsetroot() { echo cursor >&3; }
grep() { return 1; }
setxkbmap() { :; }
mktemp() { echo fake; }
rm() { :; }
sleep() { :; }
prepare() { return "$status"; }
openbox() { echo "wm $GTK_THEME $LANG"; }
pcmanfm() { :; }
tint2() { echo "panel $2"; }
"""

def run(bus="", user="guest", status=0, panel=False):
    with TemporaryDirectory() as tmp:
        profile = Path(tmp)/"custom profile/lad"
        profile.mkdir(parents=True)
        (profile/"theme").write_text("light\n")
        (profile/"language").write_text("en\n")
        (profile/"auto-check").touch()
        if panel:
            (profile/"panel.conf").touch()
        code = stubs + "\nuser=$2 status=$3\nsession() {\n" + script + "\n}\nsession\n"
        result = subprocess.run([sh, "-s", "--", bus, user, str(status)], cwd=tmp,
                                input=code.encode(), capture_output=True, timeout=5)
        assert result.returncode == status and not result.stderr, result
        return sorted(result.stdout.decode().splitlines())

normal = ["cursor", "notify", "setup", "wm Adwaita en_US.UTF-8"]
boot = run()
assert boot == sorted(normal + ["dbus Adwaita en_US.UTF-8", "panel /usr/share/lad/tint2rc"]), boot
assert run("running", panel=True) == sorted(normal + ["panel custom profile/lad/panel.conf"])
assert run(user="oppc-init") == ["cursor", "welcome"]
assert run("running", status=1) == ["cursor"]
print("startup: 4 mocked paths passed")
