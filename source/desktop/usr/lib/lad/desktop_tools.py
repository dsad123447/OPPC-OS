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


def _publish(path, text, *, shortcut=False):
    stream=tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                       prefix=".oppc-", delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(text)
        if shortcut:
            temp.chmod(0o755)
            os.link(temp,path)
        else:
            temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    _publish(path,text)


def panel_pins():
    try:
        pins = json.loads(PANEL_PINS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(pins, list):
        return []
    return [p for p in pins if isinstance(p, str) and Path(p).is_absolute()
            and not any(c in p for c in "\r\n") and Path(p).suffix == ".desktop"]


def panel_layout():
    try:
        if (STATE / "layout").read_text(encoding="utf-8").strip() == "meridian":
            return "meridian"
    except (OSError, UnicodeError):
        pass
    return "classic"


def set_layout(layout):
    if layout not in ("meridian", "classic"):
        raise ValueError(layout)
    save(STATE / "layout", layout)
    refresh_panel()


def write_panel():
    template = "meridian.tint2rc" if panel_layout() == "meridian" else "tint2rc"
    base = (SHARE / template).read_text(encoding="utf-8")
    if (STATE/"appearance.json").exists():
        from palette import accent,mix
        c=accent()
        base=base.replace("#57d8c5",c).replace("#b2f3e7",mix(c,"#ffffff",60))
        base=base.replace("#18454e",mix(c,"#0d182a",72)).replace("#215465",mix(c,"#0d182a",62))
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
    refresh_panel()


def refresh_panel():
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


def registered_app(token):
    import re
    from gi.repository import Gio
    if not re.fullmatch(r"[a-f0-9]{64}",token):raise ValueError()
    source=Path((STATE/"links"/token).read_text())
    if not source.is_absolute() or source.suffix!=".desktop" or not source.is_file():raise ValueError()
    if hashlib.sha256(os.fsencode(source)).hexdigest()!=token:raise ValueError()
    app=Gio.DesktopAppInfo.new_from_filename(str(source))
    if not app:raise ValueError()
    return app

def link_app(path):
    import re
    if path.is_symlink() or not path.is_file() or path.stat().st_size>8192:raise ValueError()
    data=path.read_text("utf8")
    if path.suffix==".desktop":
        token=re.search(r"^X-OPPC-Link=([a-f0-9]{64})$",data,re.M)
    else:
        token=re.fullmatch(r"OPPC1 ([a-f0-9]{64})\n",data)
    if not token:raise ValueError()
    return registered_app(token[1])

def launcher_text(app,token):
    from gi.repository import GLib
    file=GLib.KeyFile()
    src=GLib.KeyFile()
    src.load_from_file(app.get_filename(),GLib.KeyFileFlags.KEEP_TRANSLATIONS)
    group="Desktop Entry"
    icon=app.get_string("Icon") or "application-x-executable"
    custom=Path("/usr/share/icons/hicolor/scalable/apps")/(icon+".svg")
    if icon.startswith("oppc-") and custom.is_file():icon=str(custom)
    for key in ("Name","Name[ru]","Name[zh_CN]","Name[en]"):
        try:file.set_string(group,key,src.get_string(group,key))
        except GLib.Error:pass
    for key,value in (("Type","Application"),("Icon",icon),("Exec","/usr/bin/oppc-link --id "+token),("X-OPPC-Link",token)):
        file.set_string(group,key,value)
    return file.to_data()[0]

def native_link(path,app,token):
    # Publish only a complete file. Never replace a file or a dangling symlink.
    _publish(path,launcher_text(app,token),shortcut=True)

def migrate_link(path):
    target=path.with_suffix(".desktop")
    if os.path.lexists(target):return
    app=link_app(path)
    token=hashlib.sha256(os.fsencode(app.get_filename())).hexdigest()
    original=("OPPC1 "+token+"\n").encode()
    if path.read_bytes()!=original:return
    backup=STATE/"shortcuts-backup-a5"/token/path.name
    backup.parent.mkdir(parents=True,exist_ok=True)
    if not backup.exists():
        with backup.open("xb") as f:f.write(original)
    if backup.read_bytes()!=original:return
    native_link(target,app,token)
    if not path.is_symlink() and path.read_bytes()==original:path.unlink()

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
    token=hashlib.sha256(os.fsencode(source.resolve())).hexdigest()
    save(STATE/"links"/token,str(source.resolve()))
    app=registered_app(token)
    for i in range(1,1001):
        name=label if i==1 else f"{label} ({i})"
        path=desktop/(name+".desktop")
        if os.path.lexists(path):continue
        try:native_link(path,app,token)
        except FileExistsError:continue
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
