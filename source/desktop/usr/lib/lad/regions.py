"""OPPC region picker. Only installed IANA names may reach timedatectl."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import gettext
from functools import lru_cache

ROOT=Path("/usr/share/zoneinfo")
@lru_cache(maxsize=1)
def catalog():
    countries={"UTC":["Etc/UTC"]}
    for line in (ROOT/"zone.tab").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):continue
        code,_,zone,*_=line.split("\t")
        if (ROOT/zone).is_file():countries.setdefault(code,[]).append(zone)
    for path in sorted((ROOT/"Etc").glob("GMT*")):
        if path.is_file() and not path.is_symlink():
            countries["UTC"].append("Etc/"+path.name)
    return countries

def current():
    try:return str(Path("/etc/localtime").resolve().relative_to(ROOT))
    except (ValueError,OSError):return "Etc/UTC"

def offset(zone):
    now=datetime.now(ZoneInfo(zone))
    off=now.strftime("%z")
    return "UTC"+off[:3]+":"+off[3:]

def names(lang):
    local=gettext.translation("iso_3166-1",languages=[{"ru":"ru","zh":"zh_CN","en":"en"}[lang]],fallback=True)
    labels={"UTC":"UTC"}
    for line in (ROOT/"iso3166.tab").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            code,name=line.split("\t",1)
            labels[code]=local.gettext(name)
    import json
    db=Path("/usr/share/iso-codes/json/iso_3166-1.json")
    if db.exists():
        for row in json.loads(db.read_text(encoding="utf8"))["3166-1"]:
            labels[row["alpha_2"]]=local.gettext(row["name"])
    labels.update({"RU":{"ru":"Россия","zh":"俄罗斯","en":"Russia"}[lang],
                   "CN":{"ru":"Китай","zh":"中国","en":"China"}[lang],
                   "US":{"ru":"США","zh":"美国","en":"United States"}[lang]})
    return labels

def picker(t,lang,existing=None):
    from gi.repository import Gtk,GLib
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
    box.country=country=Gtk.ComboBoxText()
    box.zone=zone=Gtk.ComboBoxText()
    clock=Gtk.Label(xalign=0)
    note=Gtk.Label(xalign=0,wrap=True,max_width_chars=47)
    for widget in (clock,Gtk.Label(label=t("Страна или регион","Country or region","国家或地区"),xalign=0),country,
                   Gtk.Label(label=t("Часовой пояс","Time zone","时区"),xalign=0),zone,note):
        box.add(widget)
    def refresh(*_):
        key=zone.get_active_id()
        if key:
            dt=datetime.now(ZoneInfo(key))
            clock.set_markup('<span size="xx-large" foreground="#70dacf"><b>'+dt.strftime("%H:%M:%S")+'</b></span>    '+dt.strftime({"ru":"%d.%m.%Y","zh":"%Y-%m-%d","en":"%m/%d/%Y"}[lang]))
        synced=Path("/run/systemd/timesync/synchronized").exists()
        note.set_text(t("Время сверено по сети","Network time synchronized","时间已通过网络同步") if synced else
                      t("Время ещё не сверено. Подключите интернет для автоматической синхронизации.","Time not yet verified. Connect to the internet for automatic sync.","时间尚未同步。联网后将自动同步。"))
        return True
    zones=catalog()
    labels=names(lang)
    cities={"Moscow":"Москва","Kaliningrad":"Калининград","Kirov":"Киров","Samara":"Самара","Volgograd":"Волгоград","Astrakhan":"Астрахань","Saratov":"Саратов","Ulyanovsk":"Ульяновск","Yekaterinburg":"Екатеринбург","Omsk":"Омск","Novosibirsk":"Новосибирск","Krasnoyarsk":"Красноярск","Irkutsk":"Иркутск","Yakutsk":"Якутск","Vladivostok":"Владивосток","Magadan":"Магадан","Kamchatka":"Камчатка","Tomsk":"Томск","Barnaul":"Барнаул","Sakhalin":"Сахалин","Anadyr":"Анадырь","Chita":"Чита","Minsk":"Минск","Almaty":"Алматы","Tashkent":"Ташкент"} if lang=="ru" else ({"Shanghai":"北京 / 上海","Urumqi":"乌鲁木齐","Hong_Kong":"香港","Taipei":"台北"} if lang=="zh" else {})
    def changed(*_):
        code=country.get_active_id()
        if not code:return
        zone.remove_all()
        for key in sorted(zones[code],key=lambda z:(datetime.now(ZoneInfo(z)).utcoffset(),z)):
            name=key.split("/")[-1]
            zone.append(key,offset(key)+"    "+cities.get(name,name.replace("_"," ")))
        default={"UTC":"Etc/UTC","RU":"Europe/Moscow","CN":"Asia/Shanghai","US":"America/New_York","CA":"America/Toronto","AU":"Australia/Sydney"}.get(code)
        if not default or not zone.set_active_id(default):zone.set_active(0)
    for code in sorted(zones,key=lambda k:labels.get(k,k).casefold()):
        country.append(code,labels.get(code,code)+"  ·  "+code)
    country.connect("changed",changed)
    zone.connect("changed",refresh)
    initial=next((k for k,v in zones.items() if existing in v),{"ru":"RU","zh":"CN","en":"US"}[lang])
    country.set_active_id(initial)
    if existing:zone.set_active_id(existing)
    timer=GLib.timeout_add_seconds(1,refresh)
    box.connect("destroy",lambda *_:GLib.source_remove(timer))
    return box
