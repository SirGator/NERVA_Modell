"""Independently integrate each local coincidence in the signed retinal stimulus."""

from itertools import product

import numpy as np


class Regions:
    def __init__(self, pixels, settings):
        x = np.array([p % 1280 for p in pixels], dtype=int)
        y = np.array([p // 1280 for p in pixels], dtype=int)
        width = settings["width"]
        radius = settings["radius"]
        groups = list(zip(y // width, x // width, strict=True))
        indices = {k: i for i, k in enumerate(sorted(set(groups)))}
        self.n = len(indices)
        self.cells = 2 * self.n
        self.owner = np.array([indices[k] for k in groups], dtype=int)
        self.minimum = settings["minimum"]
        self.mode = settings["mode"]
        self.contacts = self.cells
        self.links = []
        # Count afferents to each receptive field, including silent contacts.
        for dy, dx in product(range(-radius, radius + 1), repeat=2):
            col = (x // width + dx) * width
            row = (y // width + dy) * width
            targets = np.array([indices.get((a + dy, b + dx), -1) for a, b in groups], dtype=int)
            src = np.flatnonzero(targets >= 0)
            gain = np.exp(-np.hypot((col - x) / 1280, (row - y) / 800) * 0.05)
            self.links.append((src, targets[src], gain[src]))
            self.contacts += 2 * len(src)

    def integrate(self, pulse, cue, cells):
        support = np.zeros(self.n)
        active = pulse.sum(axis=1)
        for src, targets, gain in self.links:
            np.add.at(support, targets, active[src] * gain)
        enough = support >= self.minimum - 0.5
        if self.mode == "local":
            relays = enough & bool(cue)
        elif self.mode in ("global", "blocked"):
            relays = np.full(self.n, self.mode == "global" and bool(cue))
        else:
            raise ValueError("unapproved regional circuit")
        cells[::2] = 11 * enough
        cells[1::2] = 31 * relays
        return relays[self.owner, None]
