"""Replay local contrast learning directly from archived signed RGB differences."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from math import exp
from pathlib import Path
from statistics import mean

import numpy as np

from sensory_field.inputs import read as recordings

from .inputs import SOURCES, TEST, TRAIN
from .trials import read


@cache
def archive(source):
    return recordings(SOURCES / (source + ".json.gz"))[1]


def compact(signed, width):
    bits = {(abs(p) - 1) % width + 1j * ((abs(p) - 1) // width): p > 0 for p in signed}
    counts = Counter()
    for where, on in bits.items():
        for r in range(1, 5):
            mask = 0
            j = 0
            for y in (-1, 0, 1):
                for x in (-1, 0, 1):
                    if x == y == 0:
                        continue
                    mask += int(bits.get(where + r * (x + 1j * y)) == on) << j
                    j += 1
            counts[1024 * on + 256 * (r - 1) + mask] += 1
    mass = Counter()
    for k, v in counts.items():
        mass[((k * 2654435769) & 0xFFFFFFFF) // (1 << 25)] += min(4, v)
    return sorted(sorted(mass, key=lambda i: (-mass[i], i))[:24])


class Replay:
    def __init__(self, result, settings):
        self.cfg = settings
        self.ids = result["pixels"]
        self.idx = {p: i for i, p in enumerate(self.ids)}
        self.n = len(self.ids)
        x = np.array([p % 1280 for p in self.ids])
        y = np.array([p // 1280 for p in self.ids])
        self.attenuation = np.exp(-np.hypot(x / 1280, y / 800) * 0.05)
        # Discrete input addresses are separated by 0.25/width in physical space.
        self.near = []
        count = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                g = np.array(
                    [
                        self.idx.get(p + dx + 1280 * dy, self.n)
                        if 0 <= p % 1280 + dx < 1280
                        else self.n
                        for p in self.ids
                    ]
                )
                distance = np.hypot(dx / 1280, dy / 800) * 0.25
                count += int(np.sum(g < self.n))
                self.near.append((g, settings["neighbor"] * exp(-distance / 5)))
        self.added = 2 * int("onset" in settings)
        if (
            result["contacts"] != 12 * self.n + 4 * count + self.added
            or result["cells"] != 8 * self.n + 2 + self.added
        ):
            raise ValueError("unexpected retinal budget")
        self.w = np.full((self.n, 2), 0.0001)
        self.counts = Counter()

    def drive(self, spikes):
        drive = self.cfg["direct"] * spikes
        padded = np.vstack((spikes, np.zeros((1, 2), dtype=bool)))
        for g, weight in self.near:
            drive += padded[g] * weight
        return drive

    def frame(self, raw, log, learning):
        x = np.zeros(self.n)
        for p, rgb in raw:
            x[self.idx[p]] = sum(rgb) / 3
        cell = np.zeros(2 + 8 * self.n + self.added, dtype=np.int64)
        if raw:
            cell[:2] = 1
        pulse = np.column_stack((x, -x)) >= self.cfg["threshold"]
        if onset := self.cfg.get("onset"):
            fired = pulse.sum(axis=0) >= onset["minimum"]
            cell[-2:] = fired
            cell[0] = 21 if sum(fired) >= 1 + onset["both"] else 0
        matrix = cell[2 : 2 + 8 * self.n].reshape(self.n, 8)
        prior = (
            self.w * self.attenuation[:, None] >= 0.1875
            if cell[0]
            else np.zeros_like(self.w, dtype=bool)
        )
        later = pulse & ~prior
        matrix[:, :2] = 101 * prior + 301 * later
        before = self.drive(prior)
        prompt = before >= 1
        slow = (before * exp(-0.2) + self.drive(later) >= 1) & ~prompt
        matrix[:, 2:6] = np.repeat(201 * prompt + 401 * slow, 2, axis=1)
        predicted = prompt[:, 0].astype(int) - prompt[:, 1]
        method = {"subtract": -1, "cut": 0, "add": 1}[self.cfg["feedback"]]
        delta = x + 255 * method * predicted
        matrix[:, 6] = 301 * (delta >= 48)
        matrix[:, 7] = 301 * (delta <= -48)
        ok = []
        if cell[0] and learning and self.cfg["rate"]:
            for activated, d in ((prior, 0), (later, 200)):
                ok.extend(np.flatnonzero(activated.ravel()).tolist())
                room = 1 - self.w[activated]
                self.w[activated] -= room * np.expm1(-self.cfg["rate"] * exp(-d / 1200) / room)
        if sorted(ok) != log["changes"]:
            raise ValueError("wrong plastic contact")
        actual = np.zeros_like(cell)
        for t, hexes in log["events"]:
            ids = np.unpackbits(
                np.frombuffer(
                    int(hexes, 16).to_bytes((len(cell) + 7) // 8, "little"), dtype=np.uint8
                ),
                bitorder="little",
            )
            where = np.flatnonzero(ids)
            if np.any(actual[where]):
                raise ValueError("double spike")
            actual[where] = t
        if not np.array_equal(cell, actual):
            i = int(np.flatnonzero(cell != actual)[0])
            raise ValueError(("retinal spike", i, cell[i], actual[i]))
        signal = [
            (self.ids[i] + 1) * (1 if delta[i] > 0 else -1)
            for i in np.flatnonzero(abs(delta) >= 48)
        ]
        if signal != log["signal"] or compact(signal, 1280) != log["cue"]:
            raise ValueError("invalid residual field or electrode")
        self.counts.update({"spikes": int(np.count_nonzero(cell)), "updates": len(ok), "frames": 1})

    def check_weights(self, weights):
        if not np.allclose(self.w.ravel(), weights, atol=2e-7, rtol=0):
            raise ValueError(("incorrect weights", max(abs(self.w.ravel() - weights))))
        self.counts["weights"] += len(weights)


def contrast():
    """Measure the common component. This diagnostic never supplies a stimulus."""
    totals = {}
    for v in TRAIN + TEST:
        history = []
        for key in "imcxwghry":
            pair = [
                {p: tuple(rgb) for p, rgb in archive(s)[v, key]["changes"]}
                for s in ("still", "stimuli")
            ]
            a, b = pair
            zero = (0, 0, 0)
            history.append(
                {
                    p: tuple(y - x for x, y in zip(a.get(p, zero), b.get(p, zero), strict=True))
                    for p in a.keys() | b.keys()
                    if a.get(p) != b.get(p)
                }
            )
        if any(row != history[0] for row in history):
            raise ValueError("the common component depends on the glyph")
        counts = Counter(history[0].values())
        if set(counts) != {(-255,) * 3, (255,) * 3} or len(set(counts.values())) != 1:
            raise ValueError("unexpected contrast geometry")
        totals[v] = len(history[0])
    return totals


def audit(rows, estimates):
    totals = Counter()
    observed = set()
    for row in rows:
        meta = row["description"]
        v = (TRAIN + TEST)[meta["seed"]]
        k = meta["name"]
        spec = meta["spec"]
        result = row["records"][0]["response"]
        net = Replay(result, spec["settings"])
        for q, p in zip(spec["letters"], result["exposure"], strict=True):
            raw = archive(spec["source"])[v, q]["changes"]
            net.frame([(i + spec["shift"], rgb) for i, rgb in raw], p, True)
        net.check_weights(result["weights"])
        rates = defaultdict(list)
        for q, p in zip("imcxwghry-", result["tests"], strict=True):
            net.frame(archive(spec["test"])[v, q]["changes"], p, False)
            if q not in "imcxwg":
                continue
            still = archive("still")[v, q]
            ref = {i - 64 for i in still["compact"]}
            cursor = {i - 64 for i in archive("stimuli")[v, q]["compact"]}
            quiet = {i + 1 for i, c in still["changes"] if sum(c) >= 144}
            rates["residual"].append(len(quiet ^ set(p["signal"])))
            rates["field"].append(quiet == set(p["signal"]))
            rates["different"].append(len(ref ^ set(p["cue"])))
            rates["exact"].append(ref == set(p["cue"]))
            rates["same_input"].append(cursor == set(p["cue"]))
        if {m: mean(y) for m, y in rates.items()} != estimates["views"][v][k] or (v, k) in observed:
            raise ValueError("incorrect view or repeated condition")
        observed.add((v, k))
        totals.update(net.counts)
    if observed != {(v, k) for v in estimates["views"] for k in estimates["means"]}:
        raise ValueError("missing graph")
    return dict(totals, graphs=len(rows), offsets=contrast())


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates)))
