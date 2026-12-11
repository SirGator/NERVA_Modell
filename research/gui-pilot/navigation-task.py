#!/usr/bin/python3
"""Seven-position A/D task for the Debian Xfce guest. No agent connection."""
import math
import sys

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

TRAIN = [(3, 0), (3, 0), (3, 6), (3, 6)]
TEST = [(3, 5), (2, 1), (4, 5), (3, 2), (3, 1), (2, 3), (4, 3), (3, 4)]
TRIALS = TRAIN + TEST


class Task(Gtk.Window):
    def __init__(self, reversed_keys):
        super().__init__(title="NERVA   •   Navigation")
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(False)
        canvas = Gtk.DrawingArea()
        canvas.set_size_request(960, 512)
        canvas.connect("draw", self.draw_task)
        self.add(canvas)
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.pressed)
        self.sign = -1 if reversed_keys else 1
        self.reset()

    def reset(self):
        self.trial = self.score = 0
        self.start_trial()

    def start_trial(self):
        self.x, self.goal = TRIALS[self.trial]
        self.history = ""

    def pressed(self, _, event):
        key = Gdk.keyval_name(event.keyval)
        if key == "Escape":
            Gtk.main_quit()
        elif key == "r":
            self.reset()
        elif key == "space" and self.trial + 1 < len(TRIALS):
            self.trial += 1
            self.start_trial()
        elif key in ("a", "d") and self.x != self.goal and len(self.history) < 12:
            dx = self.sign * (1 if key == "d" else -1)
            self.x = max(0, min(6, self.x + dx))
            self.history += key.upper()
            if self.trial >= len(TRAIN) and self.x == self.goal:
                self.score += 1
        self.queue_draw()
        return True

    def draw_task(self, _, ctx):
        white, dim = "f1f5fc", "a0b2c9"
        coral, mint = "ff7148", "aff9cf"

        def color(hexcode):
            ctx.set_source_rgb(*(v / 255 for v in bytes.fromhex(hexcode)))

        def bar(x, y, w, h, fill):
            color(fill)
            ctx.rectangle(x, y, w, h)
            ctx.fill()

        def label(x, y, text, size, fill=white, bold=False, centered=False):
            color(fill)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, int(bold))
            ctx.set_font_size(size)
            width = ctx.text_extents(text).x_advance
            ctx.move_to(x - (width / 2 if centered else 0), y)
            ctx.show_text(text)

        def circle(x, radius, fill, stroke=0):
            color(fill)
            ctx.new_path()
            ctx.arc(x, 262, radius, 0, 2 * math.pi)
            if stroke:
                ctx.set_line_width(stroke)
                ctx.stroke()
            else:
                ctx.fill()

        testing = self.trial >= len(TRAIN)
        hit = self.x == self.goal
        index = self.trial + 1 - (len(TRAIN) if testing else 0)
        total = len(TEST) if testing else len(TRAIN)
        accent = mint if testing else coral
        bar(0, 0, 960, 512, "101926")
        # The camera uses the fixed three-bar logo to locate the window.
        bar(40, 26, 6, 24, coral)
        bar(50, 20, 6, 30, coral)
        bar(60, 32, 6, 18, coral)
        label(82, 47, "NERVA", 23, white, True)
        label(208, 46, "VISUELLE NAVIGATION", 15, dim, True)
        if self.sign < 0:
            label(462, 46, "A / D vertauscht", 15, mint, True)
        label(748, 46, "Treffer im Test", 15, dim)
        label(882, 47, f"{self.score} / {len(TEST)}", 17, mint, True)
        bar(40, 76, 880, 1, "314059")
        phase = "Test" if testing else "Erkundung"
        label(40, 130, f"{phase}   {index:02} / {total:02}", 30, accent, True)
        note = "NERVA wählt die Tasten" if testing else "Vorgegebene Tastenfolge"
        label(40, 161, note, 17, dim)
        for i in range(total):
            w = 224 / total
            bar(696 + i * w, 120, w - 5, 6, accent if i < index else "344760")
        bar(144, 260, 672, 4, "364963")
        for i in range(7):
            x = 144 + 112 * i
            circle(x, 7, "475e7c")
            label(x, 343, str(i), 16, dim, centered=True)
        circle(144 + 112 * self.goal, 42, mint, 6)
        circle(144 + 112 * self.x, 23, coral)
        bar(40, 383, 880, 1, "314059")
        label(40, 423, "TASTEN", 14, dim, True)
        label(40, 463, "  ".join(self.history) or "–", 23, white, True)
        label(590, 423, "POSITION", 14, dim, True)
        label(590, 463, str(self.x), 23, coral, True)
        label(725, 423, "ZIEL", 14, dim, True)
        label(725, 463, str(self.goal), 23, mint, True)
        if hit:
            label(805, 462, "Erreicht", 21, mint, True)


if __name__ == "__main__":
    task = Task("--reversed" in sys.argv)
    task.show_all()
    # A pointer over the track would be a third bright mark in the QMP image.
    cursor = Gdk.Cursor.new_for_display(task.get_display(), Gdk.CursorType.BLANK_CURSOR)
    task.get_window().set_cursor(cursor)
    Gtk.main()
