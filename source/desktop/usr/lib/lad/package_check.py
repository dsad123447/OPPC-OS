"""Local verification. Never run maintainer scripts or trust adjacent plain hashes."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess as sp
import sys
if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from oppc_i18n import t

def checking():
    return t("Проверяем SHA-256…","Checking SHA-256…","正在验证 SHA-256…")

def mismatch():
    return t("Контрольная сумма не совпадает. Скачайте пакет заново.",
             "Checksum mismatch. Download the package again.","校验和不匹配。请重新下载软件包。")

def stamp(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

def check(path,progress=None):
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or not before.st_size or path.suffix.lower()!=".deb":
        raise ValueError(path.name)
    h=hashlib.sha256()
    with os.fdopen(os.open(path,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY),"rb") as f:
        if stamp(os.fstat(f.fileno()))!=stamp(before):raise ValueError(mismatch())
        left=before.st_size
        while left:
            chunk=f.read(min(262144,left))
            if not chunk:raise ValueError(mismatch())
            h.update(chunk)
            left-=len(chunk)
            if progress:progress(before.st_size-left,before.st_size)
    digest=h.hexdigest()
    expected=reference(path,digest,before.st_size)
    if stamp(before)!=stamp(path.lstat()):raise ValueError(mismatch())
    return digest,expected

def reference(path,digest,size):
    import github_updates
    manifest=path.with_name("OPPC-"+github_updates.architecture()+".json")
    expected=None
    if manifest.exists() or manifest.is_symlink():
        try:
            if not stat.S_ISREG(manifest.lstat().st_mode):raise ValueError()
            with os.fdopen(os.open(manifest,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW),"rb") as f:
                m=github_updates.verify(f.read(8193))
        except Exception as exc:
            raise ValueError(t("Подпись OPPC-*.json недействительна. Загрузите файлы заново.",
                               "Invalid OPPC-*.json signature. Download again.","OPPC-*.json 签名无效，请重新下载。")) from exc
        if path.name==m["file"] or digest==m["sha256"]:
            expected=m["sha256"]
            if digest!=expected or size!=m["size"]:
                raise ValueError(mismatch()+"\n"+expected+"\n"+digest)
    return expected

def details(digest,expected,source="OPPC-*.json"):
    if expected:
        return (source+" · "+t("Подпись проверена. SHA-256 совпадает","Signature verified. SHA-256 matches","签名有效。SHA-256 匹配")
                +"\n"+t("Ожидалось","Expected","预期")+"\n"+expected+"\n"+t("Вычислено","Actual","实际")+"\n"+digest)
    return t("Нет доверенной суммы. Подпись не проверена. Продолжайте только для доверенного файла.",
             "No trusted checksum. Signature unchecked. Continue only if you trust this file.",
             "没有可信校验和。签名未经验证。请仅在信任此文件时继续。")+"\nSHA-256\n"+digest

def confirm(digest,expected,source="OPPC-*.json",parent=None):
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk,Gdk,Pango
    dialog=Gtk.MessageDialog(transient_for=parent,modal=True,buttons=Gtk.ButtonsType.CANCEL,text="OPPC · SHA-256")
    label=Gtk.Label(label=details(digest,expected,source),selectable=True,wrap=True,max_width_chars=55)
    label.set_line_wrap_mode(Pango.WrapMode.CHAR)
    dialog.get_message_area().pack_start(label,True,True,4)
    copy=Gtk.Button(label=t("Копировать","Copy","复制"))
    def save(*args):
        clipboard=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text(label.get_text(),-1)
        clipboard.store()
    copy.connect("clicked",save)
    dialog.get_message_area().pack_start(copy,False,False,4)
    dialog.add_button(t("Продолжить","Continue","继续"),Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.CANCEL)
    dialog.show_all()
    try:return dialog.run()==Gtk.ResponseType.OK
    finally:dialog.destroy()

def interactive(path):
    with sp.Popen(["zenity","--progress","--auto-close","--title=OPPC","--text="+checking()],
                  stdin=sp.PIPE,text=True) as bar:
        last=-1
        def report(n,total):
            nonlocal last
            value=n*99//total
            if value!=last:
                print(value,file=bar.stdin,flush=True)
                last=value
        try:
            with bar.stdin:
                result=check(path,report)
                print(100,file=bar.stdin,flush=True)
        except BrokenPipeError:
            raise SystemExit(1) from None
        if bar.wait():raise SystemExit(1)
    return result

def notify(path,digest,identity):
    import html
    s=path.lstat()
    current=":".join(map(str,(s.st_dev,s.st_ino,s.st_size,*divmod(s.st_mtime_ns,10**9),*divmod(s.st_ctime_ns,10**9))))
    if identity!=current or not stat.S_ISREG(s.st_mode):return
    try:
        expected=reference(path,digest,s.st_size)
        message=details(digest,expected).splitlines()[0]
    except ValueError as exc:
        message=str(exc).splitlines()[0]
    if stamp(s)!=stamp(path.lstat()):return
    sp.run(["/usr/bin/notify-send","--","OPPC · DEB",html.escape(path.name[:80]+"\n"+message)],timeout=10)

if __name__=="__main__":
    notify(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
