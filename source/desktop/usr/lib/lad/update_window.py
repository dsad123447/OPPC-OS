#!/usr/bin/python3 -I
"""Run the installed OPPC verifier via sudo's graphical password protocol."""
import os,sys,subprocess as sp,threading,tempfile,hashlib,base64,shlex
from pathlib import Path
sys.path.insert(0,"/usr/lib/lad")
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,GLib
from oppc_i18n import t

def password():
    dlg=Gtk.Dialog(title="OPPC · sudo",modal=True)
    dlg.set_position(Gtk.WindowPosition.CENTER)
    dlg.add_button(t("Отмена","Cancel","取消"),Gtk.ResponseType.CANCEL)
    dlg.add_button(t("Подтвердить","Confirm","确认"),Gtk.ResponseType.OK)
    dlg.set_default_response(Gtk.ResponseType.OK)
    box=dlg.get_content_area()
    box.set_border_width(18)
    box.set_spacing(12)
    box.add(Gtk.Label(label=t("Пароль локального администратора","Local administrator password","本地管理员密码")))
    entry=Gtk.Entry(visibility=False,activates_default=True,width_chars=32)
    box.add(entry)
    toggle=Gtk.CheckButton(label=t("Показать пароль","Show password","显示密码"))
    toggle.connect("toggled",lambda w:entry.set_visibility(w.get_active()))
    box.add(toggle)
    dlg.show_all()
    entry.grab_focus()
    if dlg.run()!=Gtk.ResponseType.OK:sys.exit(1)
    print(entry.get_text(),flush=True)
    entry.set_text("")
    dlg.destroy()

def run(args,legacy=False,package=False):
    win=Gtk.Window(title="OPPC · "+t("Установка","Installation","安装"))
    win.set_default_size(620,340)
    win.set_position(Gtk.WindowPosition.CENTER)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,border_width=16)
    win.add(box)
    status=Gtk.Label(label=t("Ожидание подтверждения…","Waiting for approval…","正在等待确认…"),xalign=0,wrap=True)
    box.add(status)
    bar=Gtk.ProgressBar()
    box.add(bar)
    log=Gtk.TextView(editable=False,monospace=True,wrap_mode=Gtk.WrapMode.CHAR)
    scroll=Gtk.ScrolledWindow()
    scroll.add(log)
    box.pack_start(scroll,True,True,0)
    done=Gtk.Button(label=t("Закрыть","Close","关闭"),sensitive=False)
    done.connect("clicked",lambda *_:win.destroy())
    box.add(done)
    win.connect("delete-event",lambda *_:not done.get_sensitive())
    win.connect("destroy",Gtk.main_quit)
    win.show_all()
    def append(line):
        status.set_text(t("Установка…","Installing…","正在安装…"))
        buf=log.get_buffer()
        buf.insert(buf.get_end_iter(),line)
        if buf.get_line_count()>300:buf.delete(buf.get_start_iter(),buf.get_iter_at_line(50))
        log.scroll_to_iter(buf.get_end_iter(),0,False,0,0)
    result=[1]
    def finish(code):
        result[0]=code
        bar.set_fraction(0 if code else 1)
        done.set_sensitive(True)
        status.set_text(t("Ошибка. Подробности ниже.","Installation failed. See below.","安装失败，详情见下方。") if code else
                        t("Готово","Done","完成") if package else
                        t("Готово. Перезапустите OPPC.","Done. Restart OPPC.","已完成，请重启 OPPC。"))
    def worker():
        try:
            with tempfile.TemporaryDirectory() as tmp:
                helper=Path(tmp)/"askpass"
                helper.write_text('#!/bin/sh\nexec /usr/bin/python3 -I '+shlex.quote(str(Path(__file__).resolve()))+' --askpass\n')
                helper.chmod(0o700)
                env=dict(os.environ,SUDO_ASKPASS=str(helper))
                # Older verified installers ask APT for one confirmation after our GUI consent.
                with sp.Popen(["/usr/bin/sudo","-A","--",*args],env=env,stdin=sp.PIPE,
                              stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors="replace") as proc:
                    try:
                        if legacy:proc.stdin.write("y\n")
                        proc.stdin.close()
                    except BrokenPipeError:pass
                    for line in proc.stdout:GLib.idle_add(append,line)
                GLib.idle_add(finish,proc.returncode)
        except Exception as e:
            GLib.idle_add(append,str(e))
            GLib.idle_add(finish,1)
    def pulse():
        if done.get_sensitive():return False
        bar.pulse()
        return True
    GLib.timeout_add(130,pulse)
    threading.Thread(target=worker,daemon=True).start()
    Gtk.main()
    return result[0]

def bootstrap():
    import github_updates
    folder=Path(__file__).resolve().parent
    raw=(folder/"OPPC-armhf.json").read_bytes()
    m=github_updates.verify(raw)
    path=folder/m["file"]
    if m["tag"]!="v0.3.0-alpha6" or path.stat().st_size!=m["size"]:raise ValueError("OPPC release mismatch")
    with path.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=m["sha256"]:raise ValueError("SHA-256 mismatch")
    if sp.call(["zenity","--question","--default-cancel","--title=OPPC","--text="+
             t("Установить подписанное обновление OPPC 0.3.0 Alpha 6?","Install signed OPPC 0.3.0 Alpha 6?","安装已签名的 OPPC 0.3.0 Alpha 6 更新？")]):return 1
    return run(["/usr/lib/lad/apply-update",str(path),digest,base64.b64encode(raw).decode(),"github"],True)

if __name__=="__main__":
    if sys.argv[1:]==["--askpass"]:password()
    elif sys.argv[1:]:
        sys.exit(run(sys.argv[1:]))
    else:
        try:sys.exit(bootstrap())
        except Exception as exc:
            sp.call(["zenity","--error","--no-markup","--text="+str(exc)[:300]])
            sys.exit(1)
