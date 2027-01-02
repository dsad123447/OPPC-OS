"""Per-user appearance preferences. Never load image paths or CSS from user input."""
import json
import re
from functools import lru_cache
from desktop_tools import STATE, SHARE, save

DEFAULT = dict(mode="wall", picture="Meridian", color="#368bad", strength=0, accent="#65ddcd")
FILE = STATE / "appearance.json"

def valid(p):
    return (isinstance(p, dict) and p.get("mode") in ("wall","solid","none")
            and isinstance(p.get("picture"),str) and type(p.get("strength")) is int
            and 0 <= p["strength"] <= 100
            and all(isinstance(p.get(k),str) and re.fullmatch("#[0-9a-fA-F]{6}", p[k]) for k in ("color","accent")))

def load():
    try:
        data=json.loads(FILE.read_text(encoding="utf-8"))
        if not isinstance(data,dict): raise ValueError()
    except (OSError,ValueError):
        data={}
    p=data.get("current")
    profiles=data.get("profiles")
    return (p if valid(p) else DEFAULT.copy(),
            {k:v for k,v in profiles.items() if valid(v)} if isinstance(profiles,dict) else {})

def store(p, profiles):
    if not valid(p): raise ValueError("RGB")
    save(FILE,json.dumps(dict(current=p,profiles=profiles),ensure_ascii=False))

def rgb(s):
    return tuple(bytes.fromhex(s[1:]))

def parse(s):
    if re.fullmatch("#[a-fA-F0-9]{6}",s.strip()): return s.strip().lower()
    parts=re.split(r"[\s,;]+",s.strip())
    if len(parts)!=3 or not all(v.isdecimal() and len(v)<=3 and int(v)<=255 for v in parts):
        raise ValueError("RGB: 0–255")
    return "#"+bytes(map(int,parts)).hex()

def accent():
    return load()[0]["accent"]

def mix(c, target, weight):
    return "#"+bytes((x*(100-weight)+y*weight+50)//100 for x,y in zip(rgb(c),rgb(target))).hex()

def choices():
    files=[SHARE/"backgrounds/Meridian.svg",*sorted((SHARE/"backgrounds").glob("*.svg")),
           *sorted((SHARE/"backgrounds").glob("*.png")),SHARE/"coast.png",SHARE/"aurora.svg"]
    return {f.stem:f for f in files if f.is_file()}

@lru_cache(maxsize=1)
def table():
    data=(SHARE/"tint.lut").read_bytes()
    if len(data)!=65536: raise ValueError("tint.lut")
    return data

def render(p,width,height):
    from gi.repository import GdkPixbuf as P, GLib
    if p["mode"]!="wall":
        pix=P.Pixbuf.new(P.Colorspace.RGB,False,8,width,height)
        pix.fill(int((p["color"] if p["mode"]=="solid" else "#000000")[1:]+"ff",16))
        return pix
    src=choices().get(p["picture"])
    if not src: raise ValueError(p["picture"])
    pix=P.Pixbuf.new_from_file_at_scale(str(src),width,height,True)
    if not p["strength"]:return pix
    if not pix.get_has_alpha():pix=pix.add_alpha(False,0,0,0)
    grey=pix.copy()
    pix.saturate_and_pixelate(grey,0.0,False)
    n=pix.get_n_channels()
    data=bytearray(pix.get_pixels())
    lum=grey.get_pixels()[::n]
    for i,v in enumerate(rgb(p["color"])):
        data[i::n]=lum.translate(table()[v*256:(v+1)*256])
    tint=P.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(data)),P.Colorspace.RGB,pix.get_has_alpha(),
                                 8,pix.get_width(),pix.get_height(),pix.get_rowstride())
    if p["strength"]==100:return tint
    tint.composite(pix,0,0,pix.get_width(),pix.get_height(),0,0,1,1,P.InterpType.NEAREST,round(p["strength"]*2.55))
    return pix

def apply_bg(p):
    import subprocess
    from gi.repository import GLib
    args=["pcmanfm","--profile=lad"]
    if p["mode"]=="none":
        args+=["--wallpaper-mode=color"]
    else:
        mode="stretch" if p["mode"]=="solid" else "crop"
        if p["mode"]=="solid" or p["strength"]:
            import tempfile,os
            STATE.mkdir(parents=True,exist_ok=True)
            pic=render(p,8,8) if p["mode"]=="solid" else render(p,1920,1080)
            with tempfile.NamedTemporaryFile(dir=STATE,suffix=".png",delete=False) as f:
                path=f.name
            try:
                pic.savev(path,"png",["compression"],["2"])
                slots=[STATE/f"background-{i}.png" for i in range(2)]
                dest=min(slots,key=lambda x:x.stat().st_mtime_ns if x.exists() else 0)
                os.replace(path,dest)
                path=str(dest)
            except Exception:
                os.unlink(path)
                raise
        else:
            path=str(choices()[p["picture"]])
        args+=["--wallpaper-mode="+mode,"--set-wallpaper",path]
    subprocess.run(args,check=True,timeout=12)
    return args[-1]

def build_ui(box):
    from gi.repository import Gtk,Gdk,GLib
    from oppc_i18n import t
    from desktop_tools import refresh_panel
    from visual import apply_accent
    import threading
    current,profiles=load()
    active=[current]
    def add(widget):
        box.pack_start(widget,False,False,0)
        return widget
    def line(label,*widgets):
        row=add(Gtk.Box(spacing=8))
        row.pack_start(Gtk.Label(label=label,xalign=0),True,True,0)
        for w in widgets: row.add(w)
        return row
    def combo(items):
        w=Gtk.ComboBoxText()
        for k,v in items.items():w.append(k,v)
        return w
    preview=add(Gtk.Image())
    preview.set_size_request(240,128)
    mode=combo(dict(wall=t("Обои","Wallpaper","壁纸"),solid=t("Сплошной цвет","Solid color","纯色"),
                    none=t("Без обоев","No wallpaper","无壁纸")))
    pics=combo({k:k for k in choices()})
    line(t("Фон","Background","背景"),mode,pics)
    fields={}
    def color_field(key,label):
        btn=Gtk.ColorButton()
        entry=Gtk.Entry(width_chars=14,max_length=20)
        fields[key]=(entry,btn)
        def select(*_):
            c=btn.get_rgba()
            entry.set_text(", ".join(str(round(x*255)) for x in (c.red,c.green,c.blue)))
        btn.connect("color-set",select)
        line(label,entry,btn)
    color_field("color",t("Цвет фона · RGB","Background · RGB","背景色 · RGB"))
    slider=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
    slider.set_size_request(210,-1)
    line(t("Сила оттенка (%)","Tint (%)","色调强度 (%)"),slider)
    color_field("accent",t("Акцент · RGB","Accent · RGB","强调色 · RGB"))
    saved=Gtk.ComboBoxText.new_with_entry()
    saved.get_child().set_width_chars(14)
    saved.get_child().set_max_length(32)
    saved.get_child().set_placeholder_text(t("Название","Name","名称"))
    for name in profiles:saved.append_text(name)
    keep=Gtk.Button(label=t("Запомнить","Save preset","保存"))
    line(t("Палитра","Preset","预设"),saved,keep)
    reset=Gtk.Button(label=t("По умолчанию","Defaults","恢复默认"))
    apply=Gtk.Button(label=t("Применить","Apply","应用"))
    apply.get_style_context().add_class("suggested-action")
    line("",reset,apply)
    status=add(Gtk.Label(xalign=0,wrap=True))
    def read():
        return dict(mode=mode.get_active_id(),picture=pics.get_active_id(),strength=int(slider.get_value()),
                    **{k:parse(e.get_text()) for k,(e,b) in fields.items()})
    def restore(p):
        mode.set_active_id(p["mode"])
        if not pics.set_active_id(p["picture"]):pics.set_active(0)
        slider.set_value(p["strength"])
        for k,(e,b) in fields.items():e.set_text(", ".join(map(str,rgb(p[k]))))
    pending=[0]
    def update():
        pending[0]=0
        try:
            p=read()
            pics.set_sensitive(p["mode"]=="wall")
            slider.set_sensitive(p["mode"]=="wall")
            for w in fields["color"]: w.set_sensitive(p["mode"]!="none")
            for k,(e,b) in fields.items():
                c=Gdk.RGBA();c.parse(p[k]);b.set_rgba(c)
            preview.set_from_pixbuf(render(p,320,144))
            status.set_text("")
        except Exception as exc:status.set_text(str(exc))
        return False
    def changed(*_):
        if pending[0]:GLib.source_remove(pending[0])
        pending[0]=GLib.timeout_add(125,update)
    def remember(*_):
        name=saved.get_child().get_text().strip()
        if not name:return saved.get_child().grab_focus()
        try:
            p=read()
            fresh=name not in profiles
            store(active[0],dict(profiles,**{name:p}))
            profiles[name]=p
            if fresh:saved.append_text(name)
            status.set_text(t("Палитра сохранена","Preset saved","预设已保存"))
        except Exception as exc:status.set_text(str(exc))
    def finish(p,error):
        box.set_sensitive(True)
        if error:status.set_text(error);return False
        try:
            active[0]=p
            store(p,profiles)
            apply_accent(box)
            refresh_panel()
            status.set_text(t("Применено. Открытые приложения обновятся после перезапуска.",
                              "Applied. Reopen other apps to refresh.","已应用。请重新打开其他应用。"))
        except Exception as exc:status.set_text(str(exc))
        return False
    def commit(*_):
        if pending[0]:GLib.source_remove(pending[0]);update()
        try:p=read()
        except ValueError as exc:status.set_text(str(exc));return
        box.set_sensitive(False)
        def worker():
            try:apply_bg(p)
            except Exception as exc:GLib.idle_add(finish,p,str(exc))
            else:GLib.idle_add(finish,p,None)
        threading.Thread(target=worker).start()
    restore(current)
    for w in [pics,mode,fields["color"][0],fields["accent"][0]]:w.connect("changed",changed)
    slider.connect("value-changed",changed)
    saved.connect("changed",lambda w:restore(profiles[w.get_active_text()]) if w.get_active()>=0 and w.get_active_text() in profiles else None)
    reset.connect("clicked",lambda *_:restore(DEFAULT))
    apply.connect("clicked",commit)
    keep.connect("clicked",remember)
    changed()
