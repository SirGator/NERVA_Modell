"""Independently replay evidence against each offset and both output polarities."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean

import numpy as np

from .audit_foreground import Replay, archive
from .inputs import TEST, TRAIN
from .trials import read


class Spatial(Replay):
    def __init__(self, result, settings):
        super().__init__(result, settings)
        coord = {divmod(p, 1280): i for i, p in enumerate(self.ids)}
        self.source = np.array(
            [
                [coord.get((row + y, col + x), self.n) for y, x in product(range(-1, 2), repeat=2)]
                for row, col in coord
            ]
        )
        self.distance = np.array(
            [
                np.exp(-np.hypot(y / 800, x / 1280) * 0.05)
                for y, x in product(range(-1, 2), repeat=2)
            ]
        )

    def project(self, cell, pulse, copies):
        cfg = self.cfg["alignment"]
        first = 4 + 8 * self.n + (self.regions.cells if self.regions else 0)
        start = first + 2 * self.n
        cell[first:start] = pulse.ravel()
        incoming = np.vstack([copies, [[0, 0]]])[self.source]
        blocks = cell[start + 19 :].reshape(self.n, 9, 2, 3)
        mismatch = pulse[:, None, :] & (incoming != 201)
        blocks[:, :, :, 0] = 221 * mismatch
        excitement = np.full(9, 1.25 if cell[0] else 0.0)
        if cfg["center_only"]:
            excitement[np.arange(9) != 4] = 0
        inhibition = (mismatch.sum(axis=2) * self.attenuation[:, None]).sum(axis=0) * cfg["veto"]
        chosen = excitement - inhibition >= 1
        veto = chosen.sum() >= 2
        passed = chosen & ~veto
        cell[start : start + 9] = chosen * 241
        cell[start + 9 : start + 18] = passed * 261
        cell[start + 18] = veto * 251
        self.choice = np.flatnonzero(passed).tolist()
        self.conflict = bool(veto)
        if cfg["reverse"]:
            passed = passed[::-1]
        # Coincidence between the selected relay and a possibly late copy.
        # The relay arrives at 281 us. Copiers fire at 201 us or later.
        level = 0.65 * (
            self.distance[None, :, None]
            + self.attenuation[:, None, None] * np.exp((201 - incoming) / 1000)
        )
        fire = passed[None, :, None] & (incoming > 0) & (level >= 1)
        blocks[:, :, :, 1:] = np.where(fire, incoming + 80, 0)[:, :, :, None]
        return np.any(fire & (incoming == 201), axis=1)


def probes(v):
    for j, k in enumerate("imcxwgry"):
        for i in range(9):
            dx, dy = divmod((j * 2 + 5 * i) % 9, 3)
            x, y = dx - 1, dy - 1
            yield ("near" if x or y else "central", k, x, y)
            yield ("still", k, -x, -y)
        for x, y in [(0, -2), (0, 2), (-2, 0), (2, 0)]:
            yield ("far", k, x, y)
        yield ("extra", k, 1, 1)
        yield ("quiet_extra", k, 0, 0)


def inspect(v, result, spec, totals):
    model = Spatial(result, spec["settings"])
    (first,) = result["exposure"]
    model.frame(archive("stimuli")[v, "h"]["changes"], first, True)
    model.check_weights(result["weights"])
    out = defaultdict(Counter)
    tests = result["tests"]
    for (condition, k, x, y), trace in zip(probes(v), tests[:-2], strict=True):
        delta = y * 1280 + x
        quiet = archive("still")[v, k]
        sample = quiet if condition in ("still", "quiet_extra") else archive("stimuli")[v, k]
        image = [(p + delta, c) for p, c in sample["changes"]]
        expected = {i + delta + 1 for i, c in quiet["changes"] if c[0] >= 48}
        n = {"extra": 1, "quiet_extra": 16}.get(condition, 0)
        for i in range(n):
            image.append((20496 + i, [-255] * 3))
            expected.add(-(20497 + i))
        model.frame(image, trace, False)
        raw = {(i + 1) * (1 if c[0] > 0 else -1) for i, c in image if abs(c[0]) >= 48}
        observed = set(trace["signal"])
        choice = [(1 - index % 3, 1 - index // 3) for index in model.choice]
        out[condition].update(
            {
                "field": observed == expected,
                "exact": {n + 64 for n in trace["cue"]} == set(quiet["compact"]),
                "raw": observed == raw,
                "relay": bool(choice),
                "aligned": choice == [(x, y)],
                "conflict": model.conflict,
            }
        )
    model.frame([], tests[-2], False)
    first_image = archive("stimuli")[v, "i"]["changes"]
    model.frame([(p - 1281, c) for p, c in first_image], tests[-1], False)
    if tests[-1] != tests[0]:
        raise ValueError("repeated input changed")
    totals.update(model.counts)
    return {k: dict(cnt) for k, cnt in out.items()}


def audit(rows, estimates):
    totals = Counter()
    expected = set(
        product(TRAIN + TEST, ("match", "fixed", "reversed", "tie", "frozen", "weak", "cut"))
    )
    for row in rows:
        meta = row["description"]
        v = (TRAIN + TEST)[meta["seed"]]
        k = meta["name"]
        expected.remove((v, k))
        panel = inspect(v, row["records"][0]["response"], meta["spec"], totals)
        if panel != estimates["views"][v][k]:
            raise ValueError(("changed shifted condition", v, k, panel))
    means = {
        k: {
            g: {m: mean(estimates["views"][v][k][g][m] for v in TRAIN + TEST) for m in fields}
            for g, fields in panel.items()
        }
        for k, panel in estimates["views"][TRAIN[0]].items()
    }
    if expected or means != estimates["means"]:
        raise ValueError("incorrect panel")
    return dict(totals, graphs=len(rows))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
