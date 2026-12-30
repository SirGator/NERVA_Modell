"""Independently project the original analogue input through signed center-surround cells."""

from itertools import product
from math import exp, hypot

import numpy as np


class Contrast:
    def __init__(self, lookup, cfg):
        self.cfg = cfg
        n = len(lookup)
        self.cells = 8 * n + 1
        self.contacts = 9 + 10 * n
        self.near = []
        self.ring = []
        for dy, dx in product(range(-2, 3), repeat=2):
            distance = max(abs(dx), abs(dy))
            if not distance:
                continue
            ids = np.array([lookup.get((y + dy, x + dx), n) for y, x in lookup])
            self.contacts += (2 if distance == 2 else 4) * int(np.sum(ids < n))
            region = self.ring if distance == 2 else self.near
            region.append((ids, exp(-hypot(dx / 1280, dy / 800) / 20)))

    def frame(self, project, raw):
        cfg = self.cfg
        strong = np.zeros((project.n, 2), dtype=bool)
        for p, rgb in raw:
            val = sum(rgb)
            if abs(val) >= 3 * cfg["level"] - 1:
                strong[project.idx[p], int(val < 0)] = True
        extra = np.vstack([strong, [[False, False]]])
        current = 0.9 * strong
        for ids, scale in self.near:
            current += 0.1 * scale * extra[ids]
        for ids, scale in self.ring:
            current -= 0.1 * cfg["surround"] * scale * extra[ids]
        dense = current >= 0.8 + (cfg["minimum"] - 0.25) * 0.1
        shutter = bool(project.choice) and cfg["motion"]
        local = 0.94 * strong + project.drive(dense, 0.08, 0.08)
        if shutter:
            local -= 1.3 * project.attenuation[:, None]
        gate = local >= 1
        project.counts["dense"] += int(dense.sum())
        project.counts["vetoes"] += int(gate.sum())
        project.counts["shutters"] += int(shutter)
        return [
            (1, strong),
            (1, strong),
            (21, dense),
            (301, gate),
            (281, np.array([shutter])),
        ], gate * cfg["veto"]
