"""Read-only local GTK library running only in the disposable Debian Live guest."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

BOOKS = {
    "Atelier": {
        "Farben": (
            "Am Morgen liegt das Papier im Schatten.\nDer rote Streifen wirkt fast braun.",
            "Ich ziehe das Blatt ans Fenster.\nEin warmer Ton kommt zum Vorschein.",
        ),
        "Kreise": (
            "Eine Tasse steht auf dem Tisch.\nIch fahre mit dem Stift am Rand entlang.",
            "Die Tasse wandert ein Stück weiter.\nZwei Kreise schneiden sich auf dem Blatt.",
        ),
    },
    "Garten": {
        "Am Teich": (
            "Ein Tropfen fällt zwischen die Blätter.\nDas Wasser zieht kleine Ringe.",
            "Das Schilf steht wieder still.\nDer Himmel kehrt in den Teich zurück.",
        ),
        "Unter Glas": (
            "Kleine Töpfe stehen im Gewächshaus.\nAuf der Erde liegt eine leere Schale.",
            "Am Abend öffne ich das Fenster.\nDraußen raschelt der alte Apfelbaum.",
        ),
    },
    "Werkstatt": {
        "Holz": (
            "Ich lege die Bretter nebeneinander.\nIn einem Astloch steckt ein Span.",
            "Eine dünne Linie läuft über das Holz.\nDie Maserung wechselt ihre Richtung.",
        ),
        "Papier": (
            "Das erste Blatt bekommt einen Falz.\nSeine Kanten liegen jetzt aufeinander.",
            "Ich öffne die beiden Hälften.\nIn der Mitte bleibt eine feine Spur.",
        ),
    },
}


class Library:
    def __init__(self, base):
        for name, books in BOOKS.items():
            folder = base / name
            folder.mkdir()
            for title, pages in books.items():
                (folder / (title + ".txt")).write_text("\f".join(pages), encoding="utf-8")
        self.base = base
        self.entries = sorted(base.iterdir())
        self.cursor = 0
        self.pages = []
        self.page = 0

    def press(self, key):
        if key in ("up", "down"):
            delta = -1 if key == "up" else 1
            if self.pages:
                self.page = max(0, min(len(self.pages) - 1, self.page + delta))
            else:
                self.cursor = max(0, min(len(self.entries) - 1, self.cursor + delta))
        elif key == "ret" and not self.pages:
            selected = self.entries[self.cursor]
            if selected.is_dir():
                self.entries = sorted(selected.glob("*.txt"))
                self.cursor = 0
            else:
                self.pages = selected.read_text(encoding="utf-8").split("\f")
                self.page = 0
        elif key == "esc":
            if self.pages:
                self.pages = []
            elif self.entries[0].parent != self.base:
                parent = self.entries[0].parent
                self.entries = sorted(self.base.iterdir())
                self.cursor = self.entries.index(parent)


def main():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

    keys = {Gdk.KEY_Up: "up", Gdk.KEY_Down: "down", Gdk.KEY_Return: "ret", Gdk.KEY_Escape: "esc"}

    class Reader:
        def __init__(self, library):
            self.library = library
            self.window = Gtk.Window(title="Leseraum")
            self.window.fullscreen()
            self.window.set_keep_above(True)
            self.area = Gtk.DrawingArea()
            self.window.add(self.area)
            self.area.connect("draw", self.draw)
            self.window.connect("notify::is-active", lambda *_: self.area.queue_draw())
            self.window.connect("key-press-event", self.typed)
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
                data = os.read(self.file, 32)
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
            if self.file is not None:
                try:
                    for packet in packets:
                        os.write(self.file, json.dumps(packet).encode("ascii") + b"\n")
                except OSError:
                    self.disconnect()
            return False

        def typed(self, _, event):
            key = keys.get(event.keyval)
            if key:
                self.library.press(key)
                self.record({"key": key, "hardware": int(event.hardware_keycode)})
            return True

        def draw(self, _, ctx):
            def ink(rgb):
                ctx.set_source_rgb(*[v / 255 for v in rgb])

            def box(x, y, w, h, fill):
                ink(fill)
                ctx.rectangle(x, y, w, h)
                ctx.fill()

            def text(x, y, value, size, fill, bold=False):
                ink(fill)
                ctx.select_font_face("DejaVu Sans", 0, int(bold))
                ctx.set_font_size(size)
                ctx.move_to(x, y)
                ctx.show_text(value)

            s = self.library
            midnight, green = (17, 34, 41), (66, 192, 173)
            pale, soft = (247, 241, 220), (172, 194, 198)
            box(0, 0, 1280, 800, midnight)
            # The existing host checks focus by sampling this invariant outer frame.
            if self.window.is_active():
                ink(green)
                ctx.rectangle(4, 4, 1272, 792)
                ctx.set_line_width(8)
                ctx.stroke()
            selected = s.entries[s.cursor]
            root = selected.parent == s.base
            trail = "LESEZIMMER" if root else "LESEZIMMER    /    " + selected.parent.name.upper()
            text(88, 85, trail, 24, green, True)
            if s.pages:
                box(88, 139, 1104, 512, pale)
                text(145, 247, selected.stem, 60, midnight, True)
                for i, line in enumerate(s.pages[s.page].splitlines()):
                    text(145, 360 + 58 * i, line, 36, midnight)
                text(145, 585, f"Seite {s.page + 1} von {len(s.pages)}", 24, midnight)
                box(145, 606, 960 * (s.page + 1) / len(s.pages), 5, (36, 119, 111))
                text(88, 730, "↑  ↓   Blättern                 Esc   Schließen", 25, soft)
            else:
                text(88, 178, "Sammlungen" if root else selected.parent.name, 54, pale, True)
                for i, item in enumerate(s.entries):
                    top = 239 + 138 * i
                    fg = midnight if i == s.cursor else pale
                    box(88, top, 1104, 118, green if i == s.cursor else (33, 56, 65))
                    text(131, top + 74, item.stem, 39, fg, True)
                    text(973, top + 69, "Ordner" if root else "Textdatei", 25, fg)
                text(88, 730, "↑  ↓   Auswahl                Eingabe   Öffnen                Esc   Zurück", 25, soft)
            if self.outbox:
                GLib.idle_add(self.report, self.outbox)
                self.outbox = []

    with TemporaryDirectory(prefix="leseraum-") as work:
        reader = Reader(Library(Path(work)))
        Gtk.main()


if __name__ == "__main__":
    main()
