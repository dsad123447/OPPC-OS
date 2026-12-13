"""Keyboard and pointer support for standalone GTK screens without a window manager."""
from gi.repository import Gdk, GLib, Gtk


class InputAssist:
    def __init__(self, window, stack, translate, mask):
        self.window, self.stack, self.t, self.mask = window, stack, translate, mask
        self.return_to = None
        self.focus = None
        self.counts = [0, 0]
        self.seat = window.get_display().get_default_seat()
        self.hotplug = []
        self.pending = 0

        page = Gtk.ScrolledWindow()
        page.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16,
                      valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
        box.set_name("card")
        page.add(box)
        form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)
        box.add(form)
        self.title = Gtk.Label(xalign=0)
        self.devices = Gtk.Label(xalign=0, wrap=True, max_width_chars=40)
        self.help = Gtk.Label(xalign=0, wrap=True, max_width_chars=40)
        self.pad = Gtk.EventBox()
        self.pad.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.pad.connect("button-press-event", self.pressed)
        self.test = Gtk.Label(margin=16)
        self.pad.add(self.test)
        self.center = Gtk.Button()
        self.center.connect("clicked", self.recenter)
        self.done = Gtk.Button()
        self.done.connect("clicked", self.toggle)
        for widget in (self.title,self.devices,self.help,self.pad,self.center,self.done):
            form.add(widget)
        stack.add_named(page,"input")
        page.show_all()
        if self.seat:
            for signal in ("device-added","device-removed"):
                self.hotplug.append(self.seat.connect(signal, self.changed))
        window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        window.connect("button-press-event",self.context)
        window.connect("map",self.changed)
        window.connect("destroy",self.disconnect)

    def disconnect(self,*_):
        for handler in self.hotplug:
            self.seat.disconnect(handler)
        if self.pending:
            GLib.source_remove(self.pending)
            self.pending = 0

    def changed(self,*_):
        # Wait until newly attached libinput devices have joined the X11 seat.
        if not self.pending:
            self.pending = GLib.timeout_add(180,self.refresh)

    def refresh(self):
        self.pending = 0
        win = self.window.get_window()
        if win:
            display = win.get_display()
            pointer = Gdk.Cursor.new_from_name(display, "left_ptr")
            if not pointer:
                pointer = Gdk.Cursor.new_for_display(display, Gdk.CursorType.LEFT_PTR)
            win.set_cursor(pointer)
            display.flush()
        if self.active():
            self.labels()
        return False

    def recenter(self,*_):
        self.changed()
        if self.seat and self.seat.get_pointer():
            screen=self.window.get_screen()
            self.seat.get_pointer().warp(screen,screen.get_width()//2,screen.get_height()//2)

    def active(self):
        return self.stack.get_visible_child_name()=="input"

    def context(self,widget,event):
        # Leave the native cut/copy/paste menu of GTK entries untouched.
        if event.button!=3 or self.active() or self.stack.get_visible_child_name()=="intro":
            return False
        target=Gtk.get_event_widget(event)
        if target and (isinstance(target,Gtk.Entry) or target.get_ancestor(Gtk.Entry)):
            return False
        self.toggle()
        return True

    def key(self,event):
        if event.keyval==Gdk.KEY_F2:
            self.toggle()
            return True
        if event.keyval==Gdk.KEY_F5:
            self.recenter()
            return True
        if not self.active():
            return False
        if event.keyval==Gdk.KEY_Escape:
            self.toggle()
            return True
        # The caller must pass Tab and Return on to the diagnostics buttons.
        return None

    def toggle(self,*_):
        if self.active():
            self.stack.set_visible_child_name(self.return_to)
            if self.focus is not None and self.focus.is_sensitive() and self.focus.get_mapped():
                self.focus.grab_focus()
            self.focus=None
        elif self.stack.get_visible_child_name()!="intro":
            if self.mask() is False:return
            self.focus=self.window.get_focus()
            self.return_to=self.stack.get_visible_child_name()
            self.counts=[0,0]
            self.stack.set_visible_child_name("input")
            self.labels()
            self.done.grab_focus()

    def pressed(self,widget,event):
        if event.type==Gdk.EventType.BUTTON_PRESS and event.button in (1,3):
            self.counts[int(event.button==3)]+=1
            self.labels()
        return True

    def labels(self):
        t=self.t
        self.title.set_markup('<big><b>'+t("Мышь и клавиатура","Mouse and keyboard","鼠标和键盘")+'</b></big>')
        sources=self.seat.get_slaves(Gdk.SeatCapabilities.ALL_POINTING) if self.seat else []
        # XTEST is a synthetic pointer, not evidence that a physical mouse is connected.
        count=sum("XTEST" not in device.get_name().upper() for device in sources)
        self.devices.set_text(t("Указатели в X11","X11 pointing devices","X11 指针设备")+" · "+str(count))
        self.help.set_text(t("Нажмите обе кнопки в поле ниже. Если мышь не отвечает, переподключите её к другому USB-порту и нажмите F5.",
                             "Test both mouse buttons below. If the mouse does not respond, try another USB port and press F5.",
                             "在下方测试鼠标左右键。若鼠标没有响应，请更换 USB 接口并按 F5。"))
        left=t("Левая","Left","左键")
        right=t("Правая","Right","右键")
        self.test.set_markup(f'<b>{left}   {self.counts[0]}       •       {right}   {self.counts[1]}</b>')
        self.center.set_label(t("Курсор в центр","Center pointer","指针居中")+"  ·  F5")
        self.done.set_label(t("Назад","Back","返回")+"  ·  Esc")
