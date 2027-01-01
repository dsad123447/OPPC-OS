"""OPPC Store catalog. Metadata is data only. APT resolves and authenticates files."""
from pathlib import Path
import os,re,subprocess as sp
from oppc_i18n import t

TOOLS=t("Инструменты","Tools","工具")
ART=t("Графика","Graphics","图形")
MUSIC=t("Музыка","Music","音乐")
GAMES=t("Игры","Games","游戏")
LOCAL_GAMES = {
    "half-life": ("Half-Life", ("half life", "halflife", "hl1", "xash3d", "халф лайф"),
                  t("Своя копия игры и Xash3D или Steam на ПК","Your own game data and Xash3D, or Steam on PC","需要自有游戏文件和 Xash3D，或电脑上的 Steam")),
    "mindustry": ("Mindustry", ("mindastry","миндастри","майндастри"),
                  t("Стратегия · предложил GLOR","Strategy · suggested by GLOR","策略游戏 · GLOR 推荐")),
    "steam": ("Steam", ("стим","steam-launcher"),
              t("Проверка клиента · H3 не поддерживается","Client check · H3 unsupported","检查客户端 · 不支持 H3")),
}

def local_matches(game, query):
    name, aliases, _ = LOCAL_GAMES[game]
    key = lambda s: "".join(c for c in s.casefold() if c.isalnum())
    return any(key(query) in key(value) for value in (name, *aliases))

def performance(pkg, arch, model):
    # Field notes, not an automated benchmark or package version certification.
    if arch != "armhf" or model.strip() not in ("Xunlong Orange Pi PC", "Orange Pi PC"):
        return ""
    if pkg == "supertux":
        return t("Тяжело, но идёт · сильные тормоза","Playable with heavy lag","可运行，但明显卡顿")
    if pkg == "freedoom":
        return t("Тяжело, но идёт · Phase 1, около 3 FPS в Full HD. Откройте Freedoom · OPPC H3 и выберите быстрый режим 800×600.",
                 "Runs slowly · Phase 1, about 3 FPS at 1080p. Try 800×600 Fast in Freedoom · OPPC H3.",
                 "运行缓慢 · 第一章在 1080p 下约 3 FPS，请在 Freedoom · OPPC H3 选择 800×600 快速模式。")
    return ""

def mindustry_status(arch):
    if arch=="?":
        return t("Проверка платформы…","Checking platform…","正在检查平台…")
    if arch in ("armhf","armel","i386"):
        return t("В 160.9 нет библиотек Arc для 32 бит","160.9 lacks 32-bit Arc libraries","160.9 缺少 32 位 Arc 库")
    if arch == "arm64":
        return t("160.9 · нет SDL Arc для ARM64","160.9 lacks ARM64 SDL Arc","160.9 缺少 ARM64 SDL Arc")
    if arch=="amd64":
        return t("160.9 · нужна Java · запуск не проверен","160.9 · requires Java · untested","160.9 · 需要 Java · 未测试")
    return t("Нужен нативный порт","Native port required","需要本机移植版")

CATALOG={
 "freedoom":("Freedoom I + II",GAMES,t("Две кампании · выбор разрешения","Two campaigns · resolution selector","双战役 · 可选分辨率")),
 "dsda-doom":("Doom · DSDA",GAMES,t("Движок для ваших WAD","Engine for your own WAD files","使用自己的 WAD 文件")),
 "lbreakouthd":("LBreakoutHD",GAMES,t("Аркада","Brick breaker","打砖块")),
 "frozen-bubble":("Frozen Bubble",GAMES,t("Головоломка","Puzzle","泡泡龙")),
 "supertux":("SuperTux",GAMES,t("Платформер","Platform game","平台游戏")),
 "galculator":("Galculator",TOOLS,t("Калькулятор","Calculator","计算器")),
 "geany":("Geany",TOOLS,t("Редактор кода","Code editor","代码编辑器")),
 "ristretto":("Ristretto",ART,t("Просмотр фотографий","Photo viewer","图片查看器")),
 "mtpaint":("mtPaint",ART,t("Рисование и пиксельная графика","Painting and pixel art","绘画和像素画")),
 "audacious":("Audacious",MUSIC,t("Музыкальный проигрыватель","Music player","音乐播放器")),
}
# Only add tuples after a physical board test. Key includes the exact OS build.
TESTED=set()
def checked(pkg,version,arch,model):
    return bool(version and (pkg,version,arch,model,"0.2.9-dev3") in TESTED)
def board():
    try:return Path("/proc/device-tree/model").read_text().rstrip("\x00\n")
    except OSError:return "?"
def query(*args,timeout=90):
    return sp.check_output(args,text=True,stderr=sp.PIPE,env=dict(os.environ,LC_ALL="C",LANGUAGE="C"),timeout=timeout)
def installed():
    data=query("dpkg-query","-W","-f=${Package} ${db:Status-Status} ${Version}\\n")
    return {p:v for p,s,v in (x.split() for x in data.splitlines() if len(x.split())==3) if s=="installed" and p in CATALOG}
def candidates():
    results={}
    output=query("apt-cache","policy",*CATALOG)
    name=None
    for text in output.splitlines():
        if text and not text[0].isspace():name=text.split(":")[0]
        m=re.fullmatch(r"\s*Candidate: ([0-9A-Za-z.+:~-]+)",text)
        if name in CATALOG and m:results[name]=m[1]
    return results
def transaction(action,name,version):
    if name not in CATALOG or not re.fullmatch(r"[0-9A-Za-z.+:~-]+",version):raise ValueError(name)
    if action=="uninstall":
        if installed().get(name)!=version:raise ValueError(name)
        # dpkg refuses removal if dependents need the application.
        return ["/usr/bin/dpkg","--remove",name]
    if action!="store" or candidates().get(name)!=version:raise ValueError(name)
    return ["/usr/bin/apt-get","--yes","--no-install-recommends","--no-remove",
            "-o","APT::Get::AllowUnauthenticated=false","install",name+"="+version]+(["dsda-doom"] if name=="freedoom" else [])
def estimate(name,version):
    args=transaction("store",name,version)
    data=query(args[0],"-s",*args[1:])
    packages=re.findall(r"^Inst (\S+)(?: \[[^\]]+\])? \((\S+)",data,re.M)
    if not packages:return 0,0,0
    meta=query("apt-cache","show",*[p+"="+v for p,v in packages])
    size=space=0
    seen=set()
    for block in meta.split("\n\n"):
        row=dict(re.findall(r"^(Package|Version|Architecture|Size|Installed-Size): (.+)$",block,re.M))
        key=(row.get("Package"),row.get("Version"),row.get("Architecture"))
        if key in seen or "Size" not in row:continue
        seen.add(key)
        size+=int(row["Size"])
        space+=int(row["Installed-Size"])*1024
    if len(seen)!=len(packages):raise ValueError(name)
    return len(packages),size,space
def launcher(name):
    if name not in CATALOG:raise ValueError(name)
    if name in ("dsda-doom","freedoom"):return Path("/usr/share/applications/oppc-"+name+".desktop")
    return next((Path(p) for p in query("dpkg-query","-L",name).splitlines()
                 if p.startswith("/usr/share/applications/") and p.endswith(".desktop") and Path(p).is_file()),None)
