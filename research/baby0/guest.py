"""A small offline desktop of GTK activities. No model or task score is available here."""

import json
import os
import re
from pathlib import Path


def letters(text):
    return len(text) <= 48 and all(32 <= ord(ch) <= 126 for ch in text)


NOTE_INSTRUCTION_PREFIX = "Speichern, lesen und senden: "
NOTE_SYMBOL_SUFFIX = " [Felder]"


def message_display(message):
    prefix = re.escape(NOTE_INSTRUCTION_PREFIX)
    suffix = re.escape(NOTE_SYMBOL_SUFFIX)
    match = re.fullmatch(rf"({prefix}([ab]{{2}})){suffix}", message)
    return (match[1], match[2]) if match else (message, "")


HELP = (
    "a und b schreiben unten.",
    "Ein Klick verändert ein Feld.",
    "Speichern legt eine Notiz ab.",
    "Lesen holt die Notiz zurück.",
    "Post bleibt auf diesem Rechner.",
)


class Toys:
    def __init__(self, path):
        self.path = path
        self.text = ""
        self.message = ""
        self.last = ""
        self.note = ""
        self.mark = None
        self.cursor = (640, 400)
        self.active = None
        self.values = [0] * 12

    def press(self, key):
        if key not in ("a", "b"):
            raise ValueError("unapproved key")
        self.text = (self.text + key)[-48:]
        return {"key": key}

    def letter(self, value):
        if not letters(value):
            raise ValueError("unapproved local text")
        self.message = value
        return {"received": len(value)}

    def click(self, x, y):
        col, row = int((x - 40) // 300), int((y - 100) // 200)
        if not (0 <= col < 4 and 0 <= row < 3):
            return {"click": "outside"}
        self.active = index = row * 4 + col
        function = ("color", "count", "shape", "pattern", "light", "draw", "book", "erase",
                    "write", "read", "post", "page")[index]
        outcome = {"click": function, "used": True}
        if function == "draw":
            self.mark = (x, y) if self.mark is None else None
        elif function == "erase":
            outcome["used"] = bool(self.text)
            self.text = self.text[:-1]
        elif function == "write":
            outcome["used"] = bool(self.text)
            if self.text:
                self.path.write_text(self.text, encoding="ascii")
                self.note = self.text
        elif function == "read":
            outcome["used"] = self.path.is_file()
            if outcome["used"]:
                self.text = self.path.read_text(encoding="ascii")
        elif function == "post":
            outcome["used"] = bool(self.text)
            if self.text:
                self.last = outcome["post"] = self.text
                self.text = ""
        if outcome["used"]:
            self.values[index] += 1
        return outcome


def main():
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

    class Room:
        def __init__(self):
            self.toys = Toys(Path.home() / "Notiz.txt")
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
            self.file = None
            self.pending = b""
            self.outbox = []
            self.window.show_all()
            self.window.present()
            GLib.timeout_add(25, self.poll)

        def poll(self):
            try:
                if self.file is None:
                    self.file = os.open("/dev/virtio-ports/org.nerva.ndm",
                                        os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
                data = os.read(self.file, 256)
                if not data:
                    raise OSError("disconnected")
                self.pending += data
                while b"\n" in self.pending:
                    line, self.pending = self.pending.split(b"\n", 1)
                    if line == b"?":
                        self.record({"ready": 1})
                    elif line.startswith(b"+") and line.isascii() and letters(line[1:].decode("ascii")):
                        self.record(self.toys.letter(line[1:].decode("ascii")))
                if len(self.pending) > 49:
                    self.pending = b""
            except BlockingIOError:
                pass
            except OSError:
                self.disconnect()
            return True

        def disconnect(self):
            if self.file is not None:
                os.close(self.file)
            self.file = None
            self.pending = b""
            self.outbox.clear()

        def record(self, packet):
            if self.file is not None and len(self.outbox) < 8:
                self.outbox.append(packet)
            self.area.queue_draw()

        def report(self, packets):
            # Acknowledgments are emitted only after the pending draw has run.
            if self.file is not None:
                try:
                    for packet in packets:
                        os.write(self.file, json.dumps(packet).encode("ascii") + b"\n")
                except OSError:
                    self.disconnect()
            return False

        def moved(self, _, event):
            self.toys.cursor = (int(event.x), int(event.y))
            self.area.queue_draw()

        def typed(self, _, event):
            if event.keyval in (Gdk.KEY_a, Gdk.KEY_b):
                self.record(self.toys.press(chr(event.keyval)))
            return True

        def clicked(self, _, event):
            if event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
                self.record(self.toys.click(int(event.x), int(event.y)))
            return True

        def draw(self, _, ctx):
            def color(rgb):
                ctx.set_source_rgb(*[v / 255 for v in rgb])

            def text(x, y, value, size=21, rgb=(236, 242, 248)):
                color(rgb)
                ctx.set_font_size(size)
                ctx.move_to(x, y)
                ctx.show_text(value)

            def box(x, y, w, h, fill):
                color(fill)
                ctx.rectangle(x, y, w, h)
                ctx.fill()

            def circle(x, y, r, rgb):
                color(rgb)
                ctx.arc(x, y, r, 0, 6.284)
                ctx.fill()

            s = self.toys
            v = s.values
            mint = (66, 192, 173)
            amber = (255, 190, 86)
            blue = (142, 181, 255)
            ink = (18, 30, 42)
            box(0, 0, 1280, 800, ink)
            if self.window.is_active():
                color(mint)
                ctx.rectangle(4, 4, 1272, 792)
                ctx.set_line_width(8)
                ctx.stroke()
            ctx.select_font_face("DejaVu Sans")
            text(52, 61, "POST", 19, mint)
            message, symbols = message_display(s.message)
            text(160, 62, message or "–", 21)
            for x, symbol in zip((960, 1120), symbols):
                box(x + 16, 16, 128, 68, amber if symbol == "a" else blue)
                text(x + 65, 66, symbol.upper(), 46, ink)
            for i, t in enumerate(("Farben", "Zählen", "Formen", "Folge", "Licht", "Zeichnen",
                                   "Bilderbuch", "Löschen", "Speichern", "Lesen", "Senden", "Anleitung")):
                x, y = 40 + (i % 4) * 300, 100 + (i // 4) * 200
                box(x + 4, y + 4, 292, 192, (34, 76, 80) if s.active == i else (31, 51, 70))
                text(x + 22, y + 42, t, 22, mint)
                if i == 0:
                    j = v[i] % 3
                    circle(x + 78, y + 112, 36, (mint, amber, blue)[j])
                    text(x + 139, y + 121, ("Grün", "Gelb", "Blau")[j], 28)
                elif i == 1:
                    n = 1 + v[i] % 8
                    for j in range(n):
                        circle(x + 46 + j % 4 * 39, y + 92 + j // 4 * 39, 13, amber)
                    text(x + 204, y + 134, str(n), 54)
                elif i == 2:
                    if v[i] % 2:
                        box(x + 40, y + 84, 66, 66, blue)
                        text(x + 132, y + 126, "Quadrat", 28)
                    else:
                        circle(x + 73, y + 117, 34, blue)
                        text(x + 132, y + 126, "Kreis", 28)
                elif i == 3:
                    text(x + 20, y + 120, " ".join("ababab"[:1 + v[i] % 6]), 33)
                elif i == 4:
                    circle(x + 78, y + 112, 36, amber if v[i] % 2 else ink)
                    text(x + 140, y + 121, "An" if v[i] % 2 else "Aus", 30)
                elif i == 5:
                    if s.mark:
                        circle(*s.mark, 28, amber)
                    else:
                        text(x + 22, y + 121, "Punkt setzen")
                elif i == 6:
                    text(x + 25, y + 114, ("A   Apfel", "B   Ball")[v[i] % 2], 29)
                    circle(x + 225, y + 103, 30, (230, 92, 83) if not v[i] % 2 else blue)
                    if not v[i] % 2:
                        box(x + 223, y + 63, 5, 16, mint)
                elif i == 7:
                    text(x + 25, y + 120, "Letztes Zeichen")
                elif i in (8, 9):
                    text(x + 25, y + 104, "Notiz.txt")
                    text(x + 25, y + 141, s.note[-16:] or "–", 18, amber)
                elif i == 10:
                    text(x + 25, y + 104, "Lokale Post")
                    text(x + 25, y + 141, s.last[-16:] or "–", 18, amber)
                else:
                    text(x + 18, y + 118, HELP[v[i] % len(HELP)], 14)
            text(52, 755, "TEXT", 19, mint)
            text(160, 755, s.text or "–", 28, amber)
            circle(*s.cursor, 15, (245, 248, 250))
            if self.outbox:
                GLib.idle_add(self.report, self.outbox)
                self.outbox = []

    Room()
    Gtk.main()


if __name__ == "__main__":
    main()
