from pathlib import Path
import tempfile,sys,ast,os,re,xml.etree.ElementTree as ET,subprocess
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]/"source"/"desktop"
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/"usr/lib/lad"))
import desktop_tools as dt
read=lambda p:(root/p).read_text(encoding="utf-8")
for p in ['usr/lib/lad/session-desktop','usr/lib/lad/openbox-config','usr/bin/lad-action','usr/lib/lad/desktop_tools.py']:
    ast.parse(read(p))
for path in list((root/'usr/share').rglob("*.svg"))+list((root/'usr/share').rglob("*.xml")):
    ET.parse(path)
for action in (root/"usr/share/file-manager/actions").glob("*.desktop"):
    assert "Schemes=" not in action.read_text(encoding="utf8"),action
mappings=read("usr/share/applications/oppc-link.desktop").split("MimeType=")[1].strip().split(";")
for node in ET.fromstring(read("usr/share/mime/packages/oppc.xml")):
    assert node.get("type") in mappings
    icon=node.find("{*}icon").get("name")
    assert (root/f'usr/share/icons/hicolor/scalable/apps/{icon}.svg').exists(),icon
for p in (root/'usr/share/applications').glob("*.desktop"):
    s=p.read_text(encoding="utf-8")
    if 'NoDisplay=true' not in s:assert "Name[zh_CN]=" in s and "Name[ru]=" in s,p
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    dt.STATE=home/"lad"
    dt.CONFIG=home/".config"
    dt.SHARE=root/"usr/share/lad"
    dt.PANEL=dt.STATE/'panel.conf'
    dt.PANEL_PINS=dt.STATE/'panel-pins.json'
    desk=home/"Desktop"
    module={"__name__":"test"}
    src=read("usr/lib/lad/session-desktop").replace('Path("/usr/share/applications")','Path('+repr(str(root/"usr/share/applications"))+')')
    exec(compile(src,"session-desktop","exec"),module)
    with patch('subprocess.check_output',return_value=str(desk)),patch('pathlib.Path.home',return_value=home):
        module['setup_files']()
        dt.save(dt.CONFIG/'user-dirs.dirs','XDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\n')
        (home/"Downloads").mkdir()
        (home/"Documents").mkdir()
        os.environ['LANG']="ru_RU.UTF-8"
        module['shortcuts']()
        module['file_actions']()
        module['bookmarks']()
        assert (desk/'Параметры.oppc').is_file()
        assert len(list(desk.glob('*.oppc')))==9
        original=(desk/'Параметры.oppc').read_bytes()
        (desk/'Заметки.oppc').write_text('custom')
        (desk/'Проверка файлов.oppc').unlink()
        (desk/'Приложения.oppc').write_text('My custom data')
        (desk/'Applications.oppc').write_text('My EN data')
        os.environ['LANG']="en_US.UTF-8"
        module['shortcuts']()
        module['file_actions']()
        module['bookmarks']()
        assert (desk/'Settings.oppc').read_bytes()==original
        assert (desk/'Applications.oppc').read_text()=='My EN data'
        assert (desk/'Приложения.oppc').read_text()=='My custom data'
        assert not (desk/'File Scan.oppc').exists()
        os.environ['LANG']="zh_CN.UTF-8"
        module['shortcuts']()
        module['file_actions']()
        module['bookmarks']()
        assert (desk/'设置.oppc').read_bytes()==original
        assert (desk/'Заметки.oppc').read_text()=="custom"
        assert not (desk/'文件扫描.oppc').exists()
        assert '下载' in (dt.CONFIG/'gtk-3.0'/'bookmarks').read_text(encoding='utf8')
        actions=ET.parse(dt.CONFIG/'Thunar'/'uca.xml')
        assert len(actions.findall('action'))==4
        for action in actions.findall('action'):assert len(action.findall('name'))==3
        dt.write_panel()
        first=dt.PANEL.stat().st_mtime_ns
        dt.write_panel()
        assert dt.PANEL.stat().st_mtime_ns==first
print('OPPC OS v0.2.8 Alpha Preview tests passed')
