"""Independently project the original analogue input through signed center-surround cells."""

from itertools import product
from math import exp, hypot

import numpy as np


class Contrast:
    def __init__(self, lookup, cfg):
        self.cfg = cfg
        self.edges = cfg.get("edges")
        n = len(lookup)
        self.cells = (20 if self.edges else 8) * n + 1
        self.contacts = 9 + (36 if self.edges else 10) * n
        self.near = []
        self.ring = []
        for dy, dx in product(range(-2, 3), repeat=2):
            distance = max(abs(dx), abs(dy))
            if not distance:
                continue
            ids = np.array([lookup.get((y + dy, x + dx), n) for y, x in lookup])
            count = 8 if self.edges else (2 if distance == 2 else 4)
            self.contacts += count * int(np.sum(ids < n))
            scale = exp(-hypot(dx / 1280, dy / 800) / 20)
            if distance == 2:
                self.ring.append((ids, scale, (dx, dy)))
            else:
                self.near.append((ids, scale))

    def oriented(self, dense, solid, faint):
        source = dense.astype(float) * 1.25
        if self.edges["solid"]:
            source -= solid * 1.25
        results = []
        for normal in ((-1, 0), (0, -1), (1, 0), (0, 1)):
            current = source.copy()
            for ids, scale, (x, y) in self.ring:
                if self.edges["open"] and normal[0] * x + normal[1] * y == 2:
                    continue
                current -= 0.35 * self.cfg["surround"] * scale * faint[ids]
            results.append(current >= 1)
        return results

    def frame(self, project, raw):
        cfg = self.cfg
        strong = np.zeros((project.n, 2), dtype=bool)
        outside = np.zeros_like(strong)
        faint = self.edges["faint"] if self.edges else cfg["level"]
        for p, rgb in raw:
            val = sum(rgb)
            if abs(val) >= 3 * cfg["level"] - 1:
                strong[project.idx[p], int(val < 0)] = True
            if abs(val) >= 3 * faint - 1:
                outside[project.idx[p], int(val < 0)] = True
        stages = [(1, strong), (1, outside)]
        extra = np.vstack([strong, [[False, False]]])
        outer = np.vstack([outside, [[False, False]]])
        current = 0.9 * strong
        full = 0.1 * strong
        for ids, scale in self.near:
            current += 0.1 * scale * extra[ids]
            if self.edges:
                full += 0.1 * scale * extra[ids]
                if self.edges["weak"]:
                    current -= 0.35 * scale * (outer[ids] & ~extra[ids])
        if not self.edges:
            for ids, scale, _ in self.ring:
                current -= 0.1 * cfg["surround"] * scale * outer[ids]
        dense = current >= 0.8 + (cfg["minimum"] - 0.25) * 0.1
        stages.append((21, dense))
        accepted = dense
        if self.edges:
            solid = full >= 0.85
            directions = self.oriented(dense, solid, outer)
            accepted = np.logical_or.reduce(directions)
            stages.append((21, solid))
            stages.extend((41, arr) for arr in directions)
            stages.append((61, accepted))
            project.counts["solid"] += int(solid.sum())
            project.counts["accepted"] += int(accepted.sum())
        shutter = bool(project.choice) and cfg["motion"]
        local = 0.94 * strong + project.drive(accepted, 0.08, 0.08)
        if shutter:
            local -= 1.3 * project.attenuation[:, None]
        gate = local >= 1
        project.counts["dense"] += int(dense.sum())
        project.counts["vetoes"] += int(gate.sum())
        project.counts["shutters"] += int(shutter)
        return stages + [(301, gate), (281, np.array([shutter]))], gate * cfg["veto"]
