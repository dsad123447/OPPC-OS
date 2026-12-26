import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
STATE = CONFIG / "lad"
SHARE = Path("/usr/share/lad")
PANEL = STATE / "panel.conf"
PANEL_PINS = STATE / "panel-pins.json"
PIN_LAUNCHERS = STATE / "panel-launchers"


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        stream.write(text)
    temp = Path(stream.name)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def panel_pins():
    try:
        pins = json.loads(PANEL_PINS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(pins, list):
        return []
    return [p for p in pins if isinstance(p, str) and Path(p).is_absolute()
            and not any(c in p for c in "\r\n") and Path(p).suffix == ".desktop"]


def write_panel():
    base = (SHARE / "tint2rc").read_text(encoding="utf-8")
    items = []
    for entry in panel_pins():
        source = Path(entry)
        if not source.is_file():
            continue
        digest = hashlib.sha256(os.fsencode(source)).hexdigest()
        alias = PIN_LAUNCHERS / (digest + ".desktop")
        alias.parent.mkdir(parents=True, exist_ok=True)
        if not alias.is_symlink() or alias.readlink()!=source:
            alias.unlink(missing_ok=True)
            alias.symlink_to(source)
        items.append(f"launcher_item_app = {alias}\n")
    anchor = "launcher_tooltip ="
    rendered=base.replace(anchor, "".join(items) + anchor, 1)
    if not PANEL.is_file() or PANEL.read_text(encoding="utf-8") != rendered:
        save(PANEL,rendered)


def modify_panel(entry, remove=False):
    entry = str(Path(entry).absolute())
    pins = panel_pins()
    if entry in pins:
        pins.remove(entry)
    if not remove:
        pins.append(entry)
    save(PANEL_PINS, json.dumps(pins, ensure_ascii=False) + "\n")
    write_panel()
    # Refresh the panel belonging to this graphical session only.
    try:
        pid = int(panel_pid_file().read_text())
        args = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        if Path(os.fsdecode(args[0])).name == "tint2" and os.fsencode(PANEL) in args:
            os.kill(pid, signal.SIGUSR1)
    except (OSError, ValueError, KeyError):
        pass


def panel_pid_file():
    return Path(os.environ["XDG_RUNTIME_DIR"]) / ("lad-panel-" + os.environ["DISPLAY"].replace("/", "_") + ".pid")


def link_app(path):
    import re
    from gi.repository import Gio
    if not path.is_file() or path.stat().st_size>80:raise ValueError()
    token=re.fullmatch(r"OPPC1 ([a-f0-9]{64})\n",path.read_text("ascii"))
    if not token:raise ValueError()
    source=Path((STATE/"links"/token[1]).read_text())
    if not source.is_absolute() or source.suffix!=".desktop" or not source.is_file():raise ValueError()
    app=Gio.DesktopAppInfo.new_from_filename(str(source))
    if not app:raise ValueError()
    return app

def set_link_icon(path):
    from gi.repository import Gio,GLib
    try:
        icon=link_app(path).get_icon()
        file=Gio.File.new_for_path(str(path))
        key="metadata::custom-icon-name"
        if isinstance(icon,Gio.ThemedIcon):
            file.set_attribute_string(key,icon.get_names()[0],Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS,None)
        elif isinstance(icon,Gio.FileIcon):
            file.set_attribute_string("metadata::custom-icon",icon.get_file().get_uri(),Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS,None)
    except (OSError,ValueError,TypeError,AttributeError,GLib.Error):pass

def desktop_shortcut(entry, desktop=None, label=None):
    source = Path(entry)
    if desktop is None:
        desktop = Path(subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).rstrip("\n"))
    if not desktop.is_absolute() or desktop == Path.home():
        raise OSError("Desktop directory is disabled")
    desktop.mkdir(parents=True, exist_ok=True)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    if label is None:
        label=source.stem
        try:
            from gi.repository import Gio
            label=Gio.DesktopAppInfo.new_from_filename(str(source)).get_display_name()
        except (ImportError,TypeError,AttributeError):
            pass
    label=label.replace("/", "-").replace("\n"," ").strip().lstrip(".") or "OPPC"
    path=desktop/(label+".oppc")
    # Keep launch authority in the user's registry, never in the shortcut.
    registry=STATE/"links"
    token=hashlib.sha256(os.fsencode(source.resolve())).hexdigest()
    for i in range(1,1001):
        if i>1:path=desktop/f"{label} ({i}).oppc"
        try:f=path.open("x",encoding="ascii",newline="\n")
        except FileExistsError:continue
        try:
            with f:f.write("OPPC1 "+token+"\n")
            save(registry/token,str(source.resolve()))
        except OSError:
            path.unlink(missing_ok=True)
            raise
        try:set_link_icon(path)
        except ImportError:pass
        return path
    raise FileExistsError(label)


def cpu_ticks(path=Path("/proc/stat")):
    ticks = [int(value) for value in path.read_text().splitlines()[0].split()[1:9]]
    return sum(ticks), ticks[3] + ticks[4]


def cpu_percent(before, after):
    elapsed = after[0] - before[0]
    return max(0, min(100, 100 * (1 - (after[1] - before[1]) / elapsed))) if elapsed > 0 else 0


def memory(path=Path("/proc/meminfo")):
    values = {}
    for line in path.read_text().splitlines():
        key, value = line.split(":", 1)
        values[key] = int(value.split()[0]) * 1024
    return values


def temperatures(root=Path("/sys/class/thermal")):
    for zone in sorted(root.glob("thermal_zone*")):
        try:
            name = (zone / "type").read_text().strip()
            value = int((zone / "temp").read_text()) / 1000
        except (OSError, ValueError):
            continue
        if -50 <= value <= 150:
            yield name, value
