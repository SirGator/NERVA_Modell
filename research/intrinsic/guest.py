#!/usr/bin/python3
"""A local, task-free GTK environment. No network, files or host interface."""
import random


class Boards:
    def __init__(self, cycle_left=True, seed=1903):
        self.cycle = 0 if cycle_left else 1
        self.rng = random.Random(seed)
        self.position = [0, 0]

    def press(self, key):
        side = ("a", "d").index(key)
        step = 1 if side == self.cycle else self.rng.randrange(1, 4)
        self.position[side] = (self.position[side]+step) % 4


STYLE = b"""
window, .paper {background:#0d2332;}
label {font-family:"DejaVu Sans";color:#e6f4f3;}
.brand {font-size:23px;font-weight:bold;color:#81ded4;letter-spacing:3px;}
.hint {font-size:20px;color:#c0d3df;}
.board {background:#1b394c;border-radius:20px;padding:24px;}
.key {font-size:40px;font-weight:bold;}
.block {background:#2b4a5d;border-radius:12px;transition:none;}
.block.on {background:#86f5dc;}
"""


def main():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, Gtk

    def styled(widget, style):
        widget.get_style_context().add_class(style)
        return widget

    def box(vertical, spacing):
        return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                       spacing=spacing)

    def label(text, style):
        return styled(Gtk.Label(label=text), style)

    window = Gtk.Window(title="NERVA   /   Pattern room")
    css = Gtk.CssProvider()
    css.load_from_data(STYLE)
    Gtk.StyleContext.add_provider_for_screen(window.get_screen(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    root = styled(box(True, 26), "paper")
    root.set_valign(Gtk.Align.CENTER)
    root.set_halign(Gtk.Align.CENTER)
    window.add(root)
    root.add(label("NERVA     /     PATTERN ROOM", "brand"))
    pair = box(False, 32)
    root.add(pair)
    tiles = []
    for key in ("A", "D"):
        panel = styled(box(True, 18), "board")
        pair.add(panel)
        grid = Gtk.Grid(row_spacing=50, column_spacing=80)
        panel.add(grid)
        tiles.append([])
        for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)):
            tile = styled(box(False, 0), "block")
            tile.set_size_request(160, 150)
            grid.attach(tile, x, y, 1, 1)
            tiles[-1].append(tile)
        panel.add(label(key, "key"))
    root.add(label("Each key moves one light.", "hint"))
    state = Boards()

    def draw():
        for i, board in enumerate(tiles):
            for j, tile in enumerate(board):
                ctx = tile.get_style_context()
                (ctx.add_class if j == state.position[i] else ctx.remove_class)("on")

    def pressed(_, event):
        nonlocal state
        if Gdk.KEY_F1 <= event.keyval <= Gdk.KEY_F8:
            mode = event.keyval-Gdk.KEY_F1
            state = Boards(mode % 2 == 0, 1903+mode//2)
        elif event.keyval in (Gdk.KEY_a, Gdk.KEY_d):
            state.press(chr(event.keyval))
        else:
            return False
        draw()
        return True

    draw()
    window.connect("key-press-event", pressed)
    window.connect("destroy", Gtk.main_quit)
    window.fullscreen()
    window.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
