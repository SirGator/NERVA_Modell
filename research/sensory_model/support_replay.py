"""Independently recompute lateral support and all changes after the retinal replay."""

from math import exp

import numpy as np

from sensory_organization.audit_alignment import Spatial

from .spatial import measure


class Supported:
    def __init__(self, result, settings):
        support = settings["support"]
        cfg = {k: v for k, v in settings.items() if k != "support"}
        n = len(result["pixels"])
        if cfg["spread"] is None or settings != result["settings"]:
            raise ValueError("unapproved field")
        self.base = result["cells"] - 4 * n
        # The predictor has two recurrent contacts for each directed pair
        # of adjacent pixels. Each new layer adds two more per such pair.
        self.last = result["contacts"] - 2 * n
        original = result | {
            "cells": self.base,
            "contacts": result["contacts"] - 6 * n - 2 * result["recurrent_contacts"],
            "settings": cfg,
        }
        self.previous = Spatial(original, cfg)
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
        core = project.drive(pulse, self.center, cfg["lateral"]) >= 1
        gain = 0.08 if cfg["restore"] else 0.0
        passed = pulse * 0.94 + project.drive(core, 0.08, gain) >= 1
        expected = {}
        for j, (time, active) in enumerate(((321, core), (341, passed))):
            ids = np.flatnonzero(active)
            if len(ids):
                expected[time] = sum(1 << int(i) for i in ids) << (j * 2 * project.n)
                self.counts["spikes"] += len(ids)
                self.counts["support_spikes"] += len(ids)
        if {t: bits >> self.base for t, bits in events.items() if bits >> self.base} != expected:
            raise ValueError("different lateral spikes")
        output = [
            (project.ids[i] + 1) * (1 - 2 * int(s)) for i, s in zip(*np.where(passed), strict=True)
        ]
        if log["supported"] != output or measure(output, self.layout) != log["cue"]:
            raise ValueError("wrong signed transmission or projection")
        if learning and cfg["learn"] and project.cfg["rate"]:
            # The central presynaptic pulse arrives with the lateral drive.
            # Only a response at that same pixel and polarity can potentiate it.
            for j in np.flatnonzero(pulse & core):
                room = 1 - self.center.flat[j]
                if room > 0:
                    self.center.flat[j] = 1 - room * exp(-project.cfg["rate"] / room)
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
