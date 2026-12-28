"""Check video arguments, cancellation and errors without a player or network."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

sh = shutil.which("sh") or Path(shutil.which("git")).parents[1] / "usr/bin/sh.exe"
usr = Path(__file__).resolve().parents[1] / "source/desktop/usr"
script = (usr / "bin/lad-video").read_text(encoding="utf-8")
script = script.replace(". /usr/lib/lad/i18n.sh", (usr / "lib/lad/i18n.sh").read_text(encoding="utf-8"))
stubs = r"""
PATH=/nonexistent HOME=. XDG_CONFIG_HOME=config LANG=en LANGUAGE=en
status=$1 height_setting=$2
shift 2
exec 3>&1
mkdir() { :; }
cat() { printf '%s\n' "$height_setting"; }
mktemp() { echo report; }
rm() { printf 'cleanup %s\n' "$2"; }
mpv() { printf '%s\n' "$@" >&3; echo failed >&2; return "$status"; }
zenity() {
    [ "$1" != --file-selection ] || return 1
    printf '%s\n' "$@"
    IFS= read -r line < report && echo "$line"
}
"""

def run(*args, status=0, height=""):
    with TemporaryDirectory() as tmp:
        config = Path(tmp) / "config/lad"
        config.mkdir(parents=True)
        (config / "language").write_bytes(b"zh\n")
        result = subprocess.run([sh, "-s", "--", str(status), height, *args], cwd=tmp,
                                input=(stubs + script).encode(), capture_output=True, timeout=5)
        out = result.stdout.decode().splitlines()
        assert not result.stderr and result.returncode == status, (result.returncode, out, result.stderr)
        return out

assert run() == []
local = "-my file.mp4"
args = run(local)
assert args[-3:] == ["--", local, "cleanup report"] and not any("ytdl" in s for s in args)
url = "https://example.invalid/video?a=1&b=2"
for setting, expected in [("360", "360"), ("720", "720"), ("1080", "480")]:
    args = run(url, height=setting)
    assert args[-3:] == ["--", url, "cleanup report"]
    assert args[-4].count(f"[height<={expected}][fps<=30]") == 2
error = run(local, status=2)
assert "--title=无法播放视频" in error and error[-2:] == ["failed", "cleanup report"], error
print("video: 6 mocked paths passed")
