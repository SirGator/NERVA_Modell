"""Small physical operations. No program, target formula or truth checker."""
from dataclasses import dataclass, field


@dataclass
class Trays:
    staggered: bool = False
    rows: list = field(default_factory=list)
    slots: int = 0

    def add_tray(self):
        objects = {("slot", j) for j in range(self.slots)}
        if self.staggered:
            # One additional object for each tray already present.
            objects.update(("extra", i) for i in range(len(self.rows)))
        self.rows.append(objects)

    def add_slot(self):
        for row in self.rows:
            row.add(("slot", self.slots))
        self.slots += 1

    def objects(self):
        return {(i, token) for i, contents in enumerate(self.rows) for token in contents}


def count(setting, *, staggered=False, reverse=False):
    n, m = setting
    table = Trays(staggered)
    actions = [table.add_tray] * n + [table.add_slot] * m
    for action in (reversed(actions) if reverse else actions):
        action()
    return len(table.objects())


def scan(values, *, bottom=False):
    """Observe the first occupied position when scanning a vertical ruler."""
    positions = set(values)
    ruler = range(-32, 33)
    if not positions or not positions.issubset(ruler):
        raise ValueError("outside the instrument")
    return next(y for y in (ruler if bottom else reversed(ruler)) if y in positions)


def stacks(groups):
    """Empty each stack of staggered trays into a separate vertical gauge."""
    marks = []
    for rows, slots, layers in groups:
        table = Trays(staggered=True)
        for _ in range(slots):
            table.add_slot()
        for _ in range(rows):
            table.add_tray()
        pile = {(z, token) for z in range(layers) for token in table.objects()}
        marks.append(len(pile))
    return next(y for y in range(128, -1, -1) if y in marks)
