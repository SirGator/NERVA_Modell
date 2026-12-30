"""Independently recompute lateral support and all changes after the retinal replay."""

from math import exp

import numpy as np

from sensory_organization.audit_alignment import Spatial

from .contrast_replay import Contrast
from .spatial import measure


class Registered(Spatial):
    """Keep the per-pixel aligned impulse before the residual is calculated."""

    def project(self, cell, pulse, copies):
        self.aligned = super().project(cell, pulse, copies)
        return self.aligned


class Supported:
    def __init__(self, result, settings):
        support = settings["support"]
        cfg = {k: v for k, v in settings.items() if k != "support"}
        n = len(result["pixels"])
        if cfg["spread"] is None or settings != result["settings"]:
            raise ValueError("unapproved field")
        self.focus = support.get("focus")
        if self.focus not in (None, "opposite", "same", "global", "disconnected"):
            raise ValueError("unapproved local inhibition")
        self.base = result["cells"] - (6 if self.focus else 4) * n
        # The last layer and the predictor use immediate neighbors. The
        # middle layer can allocate a larger square, including silent contacts.
        radius = support.get("span", {"radius": 1, "inner": 1, "outer": 1})
        edge = radius["radius"]
        lookup = {divmod(p, 1280): j for j, p in enumerate(result["pixels"])}
        self.contrast = None
        if "contrast" in support:
            self.contrast = Contrast(lookup, support["contrast"])
            self.base -= self.contrast.cells
        counts = 0
        sources = []
        factors = []
        for y in range(-edge, edge + 1):
            for x in range(-edge, edge + 1):
                distance = max(abs(x), abs(y))
                if distance == 0:
                    continue
                ids = [lookup.get((row + y, col + x), n) for row, col in lookup]
                counts += n - ids.count(n)
                if radius["inner"] <= distance <= radius["outer"]:
                    sources.append(ids)
                    factors.append(exp(-0.05 * np.hypot(x / 1280, y / 800)))
        self.neighbors = np.array(sources, dtype=np.intp)
        self.scale = np.array(factors)[:, None, None] * support["lateral"]
        self.last = result["contacts"] - 2 * n
        original = result | {
            "cells": self.base,
            "contacts": result["contacts"]
            - (44 if self.focus else 6) * n
            - result["recurrent_contacts"]
            - (self.contrast.contacts if self.contrast else 0)
            - 2 * counts,
            "settings": cfg,
        }
        self.previous = Registered(original, cfg)
        self.counts = self.previous.counts
        self.settings = support
        self.center = np.full((n, 2), float(support["center"]))
        self.layout = cfg.get("spatial", "legacy")

    def frame(self, raw, log, learning=False):
        project = self.previous
        events = {t: int(s, 16) for t, s in log["events"]}
        if (
            len(events) != len(log["events"])
            or list(events) != sorted(events)
            or any(bits <= 0 for bits in events.values())
        ):
            raise ValueError("invalid event packet")
        original = []
        mask = (1 << self.base) - 1
        for t, bits in events.items():
            if bits & mask:
                original.append([t, format(bits & mask, "x")])
        changes = [i for i in log["changes"] if i < 2 * project.n]
        # Check the residuals against the raw RGB input before using them.
        # The electrode projection is delayed until the final layer.
        upstream = {"events": original, "changes": changes, "signal": log["signal"], "cue": []}
        project.frame(raw, upstream, learning, electrodes=lambda _x, _w: [])
        pulse = np.zeros_like(self.center, dtype=bool)
        for t in log["signal"]:
            pulse[project.idx[abs(t) - 1], int(t < 0)] = True
        cfg = self.settings
        sources = np.vstack([pulse, [[False, False]]])[self.neighbors]
        core = (self.scale * sources).sum(axis=0) + pulse * self.center >= 1
        gain = 0.08 if cfg["restore"] else 0.0
        final = pulse * 0.94 + project.drive(core, 0.08, gain)
        expected = {}
        stages = []
        if self.focus:
            guard = np.full_like(pulse, bool(project.choice) and self.focus != "disconnected")
            if self.focus == "opposite":
                guard &= ~project.aligned[:, ::-1]
            elif self.focus == "same":
                guard &= ~project.aligned
            stages.append((301, guard))
            final -= guard * 1.2
            self.counts["guards"] += int(guard.sum())
        if self.contrast:
            layers, inhibition = self.contrast.frame(project, raw)
            final -= inhibition
            stages.extend(layers)
        passed = final >= 1
        stages.extend(((321, core), (341, passed)))
        offset = 0
        for time, active in stages:
            bits = int.from_bytes(np.packbits(active, bitorder="little").tobytes(), "little")
            if bits:
                expected[time] = expected.get(time, 0) | (bits << offset)
                self.counts["spikes"] += bits.bit_count()
                self.counts["support_spikes"] += bits.bit_count()
            offset += active.size
        if {t: bits >> self.base for t, bits in events.items() if bits >> self.base} != expected:
            raise ValueError("different lateral spikes")
        output = [
            (project.ids[i] + 1) * (1 - 2 * int(s)) for i, s in zip(*np.where(passed), strict=True)
        ]
        cue = measure(output, self.layout)
        if project.cfg.get("secondary_local"):
            cue.extend(128 + i for i in measure(output, "legacy"))
        if log["supported"] != output or cue != log["cue"]:
            raise ValueError("wrong signed transmission or projection")
        if learning and cfg["learn"] and project.cfg["rate"]:
            # The central presynaptic pulse arrives with the lateral drive.
            # Only a response at that same pixel and polarity can potentiate it.
            for j in np.flatnonzero(pulse & core):
                room = 1 - self.center.flat[j]
                if room > 0:
                    # The native synapse stores f32. Near saturation the
                    # stored value can reach the firing threshold exactly.
                    self.center.flat[j] = np.float32(1 - room * exp(-project.cfg["rate"] / room))
                    changes.append(self.last + int(j))
                    self.counts["support_updates"] += 1
                    self.counts["updates"] += 1
        if log["changes"] != changes:
            raise ValueError("training beyond coincident support contacts")

    def check_weights(self, record):
        self.previous.check_weights(record["weights"])
        weights = record["centers"]
        if len(weights) != self.center.size or not np.allclose(
            self.center.ravel(), weights, atol=2e-7, rtol=0
        ):
            raise ValueError("incorrect learned support")
        self.counts["weights"] += len(weights)
