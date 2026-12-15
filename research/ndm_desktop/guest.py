"""A full-screen GTK surface in the disposable Debian guest, independent of the model."""

import os

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk


class Room:
    def __init__(self):
        self.window = Gtk.Window(title="NERVA")
        self.window.fullscreen()
        self.window.set_keep_above(True)
        self.area = Gtk.DrawingArea()
        self.window.add(self.area)
        self.area.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK)
        self.area.connect("draw", self.draw)
        self.area.connect("motion-notify-event", self.moved)
        self.area.connect("button-press-event", self.clicked)
        self.window.connect("key-press-event", self.typed)
        self.window.connect("notify::is-active", lambda *_: self.area.queue_draw())
        self.window.connect("destroy", Gtk.main_quit)
        self.cursor = None
        self.mark = None
        self.own = ""
        self.other = ""
        self.channel = None
        self.pending = b""
        self.window.show_all()
        self.window.present()
        GLib.timeout_add(60, self.receive)

    def receive(self):
        try:
            if self.channel is None:
                self.channel = os.open(
                    "/dev/virtio-ports/org.nerva.ndm",
                    os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC,
                )
            data = os.read(self.channel, 256)
            if not data:
                raise OSError("disconnected")
            self.pending += data
            while b"\n" in self.pending:
                line, self.pending = self.pending.split(b"\n", 1)
                if line.isascii() and len(line) <= 48 and all(32 <= x <= 126 for x in line):
                    self.other = line.decode("ascii")
                    self.area.queue_draw()
            if len(self.pending) > 48:
                self.pending = b""
        except BlockingIOError:
            pass
        except OSError:
            self.close()
        return True

    def close(self):
        if self.channel is not None:
            os.close(self.channel)
        self.channel = None
        self.pending = b""

    def typed(self, _, event):
        if event.keyval in (Gdk.KEY_a, Gdk.KEY_b):
            ch = chr(event.keyval)
            self.own = (self.own + ch)[-48:]
            if self.channel is not None:
                try:
                    os.write(self.channel, ch.encode("ascii"))
                except OSError:
                    self.close()
            self.area.queue_draw()
        return True

    def moved(self, _, event):
        self.cursor = (event.x, event.y)
        self.area.queue_draw()

    def clicked(self, _, event):
        if event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
            self.mark = None if self.mark is not None else (event.x, event.y)
            self.area.queue_draw()
        return True

    def draw(self, area, ctx):
        w, h = area.get_allocated_width(), area.get_allocated_height()

        def color(red, green, blue):
            ctx.set_source_rgb(red / 255, green / 255, blue / 255)

        color(18, 30, 42)
        ctx.paint()
        if self.window.is_active():
            # A fixed optical interlock, unrelated to actions or model activity.
            color(66, 192, 173)
            ctx.rectangle(4, 4, w - 8, h - 8)
            ctx.set_line_width(8)
            ctx.stroke()
        ctx.select_font_face("DejaVu Sans Mono")
        ctx.set_font_size(30)
        for text, y, rgb in ((self.other, 66, (192, 170, 254)), (self.own, h - 48, (243, 181, 84))):
            color(*rgb)
            ctx.move_to(48, y)
            ctx.show_text(text)
        if self.mark:
            color(243, 181, 84)
            ctx.arc(*self.mark, 46, 0, 6.284)
            ctx.fill()
        color(246, 245, 239)
        ctx.arc(*(self.cursor or (w / 2, h / 2)), 17, 0, 6.284)
        ctx.fill()


if __name__ == "__main__":
    Room()
    Gtk.main()
