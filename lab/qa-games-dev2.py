"""Exercise the launcher with simulated Zenity, game files and executables."""
import os
import runpy
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

launcher = Path(__file__).resolve().parents[1] / "source/desktop/usr/bin/oppc-game"
modules = {"oppc_i18n": Mock(t=lambda ru, en, zh: en),
           "store": Mock(mindustry_status=lambda arch: arch)}

def check(args, answers=(), *, expected=None, status=None, files=True):
    dialogs = iter(answers)
    def respond(command, **kwargs):
        assert command[0] == "zenity", command
        if "--error" in command:
            assert status == 1
            return
        answer = next(dialogs)
        return Mock(returncode=int(answer is None), stdout=(answer or "") + "\n")

    with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()), \
            patch.object(sys, "argv", ["oppc-game", *args]), patch("os.execv") as execute, \
            patch("os.chdir", side_effect=AssertionError), patch.object(Path, "is_file", return_value=files), \
            patch("shutil.which", side_effect=lambda name, **kw: tools.get(name)), \
            patch("subprocess.check_output", return_value="armhf\n"), \
            patch("subprocess.run", side_effect=respond) as run:
        try:
            runpy.run_path(str(launcher), run_name="__main__")
        except SystemExit as exc:
            assert exc.code == status, (args, exc.code)
            execute.assert_not_called()
        else:
            assert expected is not None
            execute.assert_called_once_with(expected[0], expected)
        assert not list(dialogs)
        return [call.args[0] for call in run.call_args_list]

engine = "/usr/games/dsda-doom"
tools = {"dsda-doom": engine}
def board(path):
    if path.as_posix()=="/proc/device-tree/compatible":
        return b"xunlong,orangepi-pc\0allwinner,sun8i-h3\0"
    return read_bytes(path)

read_bytes=Path.read_bytes
with tempfile.TemporaryDirectory() as user, patch.dict(os.environ, {"HOME":user,"XDG_CONFIG_HOME":user,"XDG_DATA_HOME":user}), patch.object(Path,"read_bytes",board):
    old=Path(user)/"dsda-doom/dsda-doom.cfg"
    old.parent.mkdir()
    original=b"render_screen_multiply 1\nmouse_sensitivity_horiz 19\n"
    old.write_bytes(original)
    profile=Path(user)/"oppc/dsda-2x.cfg"
    args=[engine,"-iwad",str(Path("/usr/share/games/doom/freedoom1.wad"))]
    os.environ["SDL_RENDER_DRIVER"]="old"
    os.environ["SDL_FRAMEBUFFER_ACCELERATION"]="1"
    check(["freedoom"],["1","original"],expected=args+["-geom","800x600w"])
    check(["freedoom"],["1",None],status=0)
    assert os.environ["SDL_RENDER_DRIVER"]=="old" and not profile.exists()
    direct=args+["-vidmode","Software","-geom"]
    for size in ("800x600","640x480","480x360"):
        check(["freedoom"],["1",size],expected=direct+[size+"w"])
        assert os.environ["SDL_RENDER_DRIVER"]=="software"
        assert os.environ["SDL_FRAMEBUFFER_ACCELERATION"]=="0"
    for value in (19,13):
        check(["freedoom"],["1","2x"],expected=direct+["400x300w","-config",str(profile)])
        assert profile.read_bytes()==f"mouse_sensitivity_horiz {value}\nrender_screen_multiply 2\n".encode()
        profile.write_bytes(b"mouse_sensitivity_horiz 13\nrender_screen_multiply 3\n")
        assert old.read_bytes()==original

for phase, mode in (("1", "640x480"), ("2", "480x360"), ("2", "800x600")):
    wad = Path("/usr/share/games/doom") / f"freedoom{phase}.wad"
    with patch.object(Path,"read_bytes",return_value=b"unrelated"):
        dialogs = check(["freedoom"], [phase, mode], expected=[engine, "-iwad", str(wad), "-geom", mode+"w"])
    assert dialogs[1][-6:] == ["TRUE", "640x480", "FALSE", "480x360", "FALSE", "800x600"]
check(["dsda-doom"], ["My Game.WAD", "640x480"], expected=[engine, "-iwad", "My Game.WAD", "-geom", "640x480w"])
for answers in ([None], ["3"], ["1", None], ["1", "1920x1080"]):
    check(["freedoom"], answers, status=0)
check(["freedoom"], ["2"], files=False, status=1)
tools.clear()
check(["freedoom"], status=1)
check(["mindustry"], status=1)
tools["mindustry"] = "/usr/games/mindustry"
check(["mindustry"], expected=[tools["mindustry"]])
tools["steam"] = "/usr/bin/steam"
with patch.object(os, "uname", create=True, return_value=Mock(machine="x86_64")):
    check(["half-life"], ["Steam"], expected=[tools["steam"], "-applaunch", "70"])
    check(["half-life"], [None], status=0)
check(["unknown"], status=2)
check([], status=2)
print("PASS games: windowed Doom defaults and modes, errors, cancellation, Mindustry, Half-Life, CLI")
