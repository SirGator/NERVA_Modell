"""Five read-only pre-rendered cameras. Run only inside the isolated Debian Live guest."""

import json
import os
from pathlib import Path


def main():
    import cairo
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

    folder = Path(__file__).parent
    frames = [cairo.ImageSurface.create_from_png(str(folder / f"camera{i}.png")) for i in range(5)]
    if not all((frame.get_width(), frame.get_height()) == (1280, 800) for frame in frames):
        raise ValueError("unexpected render size")

    class Scene:
        def __init__(self):
            self.index = 2
            self.window = Gtk.Window(title="Kameraansichten")
            self.window.fullscreen()
            self.window.set_keep_above(True)
            self.area = Gtk.DrawingArea()
            self.window.add(self.area)
            self.area.connect("draw", self.draw)
            self.window.connect("notify::is-active", lambda *_: self.area.queue_draw())
            self.window.connect("key-press-event", self.pressed)
            self.window.connect("destroy", Gtk.main_quit)
            self.serial = None
            self.pending = b""
            self.outbox = []
            self.window.show_all()
            self.window.present()
            display = self.area.get_display()
            blank = Gdk.Cursor.new_for_display(display, Gdk.CursorType.BLANK_CURSOR)
            self.area.get_window().set_cursor(blank)
            self.window.get_window().set_cursor(blank)
            GLib.timeout_add(25, self.poll)

        def poll(self):
            try:
                if self.serial is None:
                    self.serial = os.open("/dev/virtio-ports/org.nerva.ndm",
                                          os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
                data = os.read(self.serial, 32)
                if not data:
                    raise OSError("disconnected")
                self.pending += data
                while b"\n" in self.pending:
                    line, self.pending = self.pending.split(b"\n", 1)
                    if line == b"?":
                        self.record({"ready": 1})
                if len(self.pending) > 1:
                    self.pending = b""
            except BlockingIOError:
                pass
            except OSError:
                self.disconnect()
            return True

        def disconnect(self):
            if self.serial is not None:
                os.close(self.serial)
            self.serial = None
            self.pending = b""
            self.outbox.clear()

        def record(self, packet):
            if self.serial is not None and len(self.outbox) < 8:
                self.outbox.append(packet)
            self.area.queue_draw()

        def pressed(self, _, event):
            key = {Gdk.KEY_Left: "left", Gdk.KEY_Right: "right"}.get(event.keyval)
            if key and self.window.is_active():
                self.index = max(0, min(4, self.index + (1 if key == "right" else -1)))
                self.record({"key": key, "hardware": int(event.hardware_keycode)})
            return True

        def acknowledge(self, replies):
            if self.serial is not None:
                try:
                    for item in replies:
                        os.write(self.serial, json.dumps(item).encode("ascii") + b"\n")
                except OSError:
                    self.disconnect()
            return False

        def draw(self, _, ctx):
            if self.window.is_active():
                ctx.set_source_surface(frames[self.index], 0, 0)
            else:
                ctx.set_source_rgb(0, 0, 0)
            ctx.paint()
            if self.outbox and self.window.is_active():
                GLib.idle_add(self.acknowledge, self.outbox)
                self.outbox = []

    scene = Scene()
    Gtk.main()


if __name__ == "__main__":
    main()
