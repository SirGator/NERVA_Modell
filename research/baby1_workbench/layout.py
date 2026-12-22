"""Move the workbench panels while preserving their state inside one guest."""

from baby0.vm import FUNCTIONS, HERE, painted_cursor_guest_source, require

LAYOUTS = (
    tuple(range(len(FUNCTIONS))),
    tuple((slot + 5) % len(FUNCTIONS) for slot in range(len(FUNCTIONS))),
    tuple((7 - slot) % len(FUNCTIONS) for slot in range(len(FUNCTIONS))),
)


def layout_for_block(block, phase_blocks):
    """Keep the acquisition layout, then alternate two held-out permutations."""
    if block < phase_blocks:
        return 0
    return 1 + ((block - phase_blocks) // phase_blocks) % 2


def slot(xy):
    x, y = xy
    col, row = (x - 40) // 300, (y - 100) // 200
    require(0 <= col < 4 and 0 <= row < 3, "position outside the workbench")
    return row * 4 + col


def function_at(xy, layout):
    return FUNCTIONS[LAYOUTS[layout][slot(xy)]]


def move_layout(vm, layout):
    require(type(layout) is int and 0 <= layout < len(LAYOUTS), "invalid layout index")
    vm.read()
    vm.link.sendall(f"@{layout}\n".encode("ascii"))
    require(vm.event() == {"layout": layout}, "room layout change not confirmed")


def guest_source(painted_cursor_only, relocated_layout):
    if not relocated_layout:
        return painted_cursor_guest_source() if painted_cursor_only else None
    source = (HERE / "guest.py").read_text(encoding="utf-8")
    replacements = (
        ("        self.values = [0] * 12\n",
         f"        self.values = [0] * 12\n        self.layout = 0\n        self.layouts = {LAYOUTS!r}\n"),
        ("        self.active = index = row * 4 + col\n",
         "        cell = row * 4 + col\n        self.active = index = self.layouts[self.layout][cell]\n"),
        ("            self.mark = (x, y) if self.mark is None else None\n",
         "            self.mark = (x - 40 - col * 300, y - 100 - row * 200) if self.mark is None else None\n"),
        ('                    elif line.startswith(b"+")', '''                    elif len(line) == 2 and line[:1] == b"@" and line[1:] in b"012":
                        self.toys.layout = int(line[1:])
                        self.record({"layout": self.toys.layout})
                    elif line.startswith(b"+")'''),
        ("                x, y = 40 + (i % 4) * 300, 100 + (i // 4) * 200\n",
         "                cell = s.layouts[s.layout].index(i)\n"
         "                x, y = 40 + (cell % 4) * 300, 100 + (cell // 4) * 200\n"),
        ("                        circle(*s.mark, 28, amber)\n",
         "                        circle(x + s.mark[0], y + s.mark[1], 28, amber)\n"),
    )
    for original, replacement in replacements:
        require(source.count(original) == 1, "unexpected layout guest source")
        source = source.replace(original, replacement)
    if painted_cursor_only:
        return painted_cursor_guest_source(source)
    return source.encode("utf-8")
