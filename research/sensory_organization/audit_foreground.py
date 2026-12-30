"""Replay local contrast learning directly from archived signed RGB differences."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from math import exp
from pathlib import Path
from statistics import mean

import numpy as np

from sensory_field.inputs import read as recordings

from .audit_regions import Regions
from .inputs import SOURCES, TEST, TRAIN
from .trials import read


@cache
def archive(source):
    return recordings(SOURCES / (source + ".json.gz"))[1]


def compact(signed, width):
    return list(_compact(tuple(signed), width))


@cache
def _compact(signed, width):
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
    return tuple(sorted(sorted(mass, key=lambda i: (-mass[i], i))[:24]))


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
                self.near.append((g, exp(-distance / 5)))
        self.added = 2 * int("onset" in settings)
        recurrent = 0
        if "spread" in settings:
            if result["recurrent_contacts"] != 2 * count:
                raise ValueError("unaccounted lateral contacts")
            recurrent = 2 * count + 4 * self.n
        self.size = 8 * self.n + 2 + self.added
        budget = 12 * self.n + 4 * count + self.added + recurrent
        self.regions = None
        self.plastic = True
        if "regions" in settings:
            self.regions = Regions(self.ids, settings["regions"])
            self.size += self.regions.cells
            budget += self.regions.contacts
        if "alignment" in settings:
            self.size += 2 * self.n + 19 + 54 * self.n
            budget += 36 + 108 * self.n + 6 * (self.n + count) - 4 * self.n
        if result["contacts"] != budget or result["cells"] != self.size:
            raise ValueError("unexpected retinal budget")
        self.w = np.full((self.n, 2), 0.0001)
        self.counts = Counter()

    def drive(self, spikes, direct, strength):
        drive = direct * spikes
        padded = np.vstack((spikes, np.zeros((1, 2), dtype=bool)))
        for g, weight in self.near:
            drive += padded[g] * (strength * weight)
        return drive

    def propagate(self, cue, pulse, learning):
        """Integrate simultaneous arrivals before testing the threshold at each time."""
        cfg = self.cfg["spread"]
        strength = cfg["strength" if learning else "probe"]
        levels = np.zeros_like(self.w)
        fired = np.zeros(self.w.shape, dtype=np.int64)
        pending = {301: pulse * 1.6}
        if cue:
            pending[101] = self.w * self.attenuation[:, None] * self.plastic
        previous = 0
        while pending:
            t = min(pending)
            levels = levels * exp((previous - t) / 1000) + pending.pop(t)
            active = (levels >= 0.1875) & (fired == 0)
            fired[active] = t
            previous = t
            if strength and active.any():
                arrival = t + cfg["delay"]
                current = self.drive(active, 0.0, strength)
                pending[arrival] = pending.get(arrival, 0) + current
        # Two individually subthreshold currents. The earlier one decays until
        # the later one arrives. No copier can fire without a pulse at 201.
        delay = fired + 10 - 201
        total = self.cfg["direct"] * np.exp(np.minimum(delay, 0) / 1000)
        total += 0.64 * self.attenuation[:, None] * np.exp(-np.maximum(delay, 0) / 1000)
        copies = np.where((cue > 0) & (fired > 0) & (total >= 1), np.maximum(201, fired + 10), 0)
        return fired, copies

    def forward(self, cue, pulse):
        prior = (cue > 0) & (self.w * self.attenuation[:, None] >= 0.1875)
        later = pulse & ~prior
        gains = (self.cfg["direct"], self.cfg["neighbor"])
        before = self.drive(prior, *gains)
        prompt = before >= 1
        slow = (before * exp(-0.2) + self.drive(later, *gains) >= 1) & ~prompt
        return 101 * prior + 301 * later, 201 * prompt + 401 * slow

    def project(self, cell, pulse, copies):
        if "alignment" in self.cfg:
            raise ValueError("use the spatial replay for graphs with alignment")
        return copies == 201

    def frame(self, raw, log, learning, *, electrodes=compact):
        x = np.zeros(self.n)
        for p, rgb in raw:
            x[self.idx[p]] = sum(rgb) / 3
        cell = np.zeros(self.size, dtype=np.int64)
        if raw:
            cell[:2] = 1
        pulse = np.column_stack((x, -x)) >= self.cfg["threshold"]
        if onset := self.cfg.get("onset"):
            fired = pulse.sum(axis=0) >= onset["minimum"]
            cell[2 + 8 * self.n : 4 + 8 * self.n] = fired
            cell[0] = 21 if sum(fired) >= 1 + onset["both"] else 0
        if self.regions:
            start = 4 + 8 * self.n
            self.plastic = self.regions.integrate(
                pulse, cell[0], cell[start : start + self.regions.cells]
            )
        matrix = cell[2 : 2 + 8 * self.n].reshape(self.n, 8)
        if "spread" in self.cfg:
            times, copies = self.propagate(cell[0], pulse, learning)
        else:
            times, copies = self.forward(cell[0], pulse)
        matrix[:, :2] = times
        matrix[:, 2:6] = np.repeat(copies, 2, axis=1)
        prompt = self.project(cell, pulse, copies)
        predicted = prompt[:, 0].astype(int) - prompt[:, 1]
        method = {"subtract": -1, "cut": 0, "add": 1}[self.cfg["feedback"]]
        delta = x + 255 * method * predicted
        matrix[:, 6] = 301 * (delta >= 48)
        matrix[:, 7] = 301 * (delta <= -48)
        ok = []
        if cell[0] and learning and self.cfg["rate"]:
            active = (times >= 101) & (times < 701) & self.plastic
            ok = np.flatnonzero(active.ravel()).tolist()
            d = times[active] - 101
            taper = np.minimum(1, (600 - d) / 37.5) ** 2
            room = 1 - self.w[active]
            self.w[active] -= room * np.expm1(-self.cfg["rate"] * taper * np.exp(-d / 1200) / room)
            if "spread" in self.cfg:
                self.counts["lateral_only"] += int(np.sum(active & (times > 101) & ~pulse))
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
        if signal != log["signal"] or electrodes(signal, 1280) != log["cue"]:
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


def exposure(spec):
    letters = spec["letters"]
    if "history" not in spec:
        return [(spec["source"], k) for k in letters]
    moving = [("stimuli", k) for k in letters]
    still = [("still", k) for k in letters]
    mode = spec["history"]
    if mode == "mixed":
        return [(src, k) for k in letters for src in ("stimuli", "still")]
    return {"moving": moving, "still": still, "before": still + moving, "after": moving + still}[
        mode
    ]


def rates(net, v, source, tests, *, omit=None):
    values = defaultdict(list)
    for q, p in zip("imcxwghry-", tests, strict=True):
        net.frame(archive(source)[v, q]["changes"], p, False)
        if q == "-" or (q not in "imcxwg" if omit is None else q in omit):
            continue
        still = archive("still")[v, q]
        ref = {i - 64 for i in still["compact"]}
        cursor = {i - 64 for i in archive("stimuli")[v, q]["compact"]}
        quiet = {i + 1 for i, c in still["changes"] if sum(c) >= 144}
        values["residual"].append(len(quiet ^ set(p["signal"])))
        values["field"].append(quiet == set(p["signal"]))
        values["different"].append(len(ref ^ set(p["cue"])))
        values["exact"].append(ref == set(p["cue"]))
        values["same_input"].append(cursor == set(p["cue"]))
    if omit is not None:
        if len(values["exact"]) != 9 - len(omit):
            raise ValueError("unbalanced rotated panel")
        return {
            "field": sum(values["field"]),
            "exact": sum(values["exact"]),
            "full": all(values["exact"]),
            "complete": all(values["field"]),
        }
    return {m: mean(y) for m, y in values.items()}


def audit(rows, estimates, rotated=False, spread=False, once=False):
    spread = spread or once
    rotated = rotated or spread
    totals = Counter()
    observed = set()
    for row in rows:
        meta = row["description"]
        v = (TRAIN + TEST)[meta["seed"]]
        k = meta["name"]
        spec = meta["spec"]
        result = row["records"][0]["response"]
        net = Replay(result, spec["settings"])
        for (src, q), p in zip(exposure(spec), result["exposure"], strict=True):
            raw = archive(src)[v, q]["changes"]
            net.frame([(i + spec.get("shift", 0), rgb) for i, rgb in raw], p, True)
        net.check_weights(result["weights"])
        if "history" in spec:
            if len(result["tests"]) != 20:
                raise ValueError("the two recordings must share one graph")
            measured = {
                s: rates(
                    net,
                    v,
                    s,
                    result["tests"][j * 10 : j * 10 + 10],
                    omit=spec["letters"] if rotated else None,
                )
                for j, s in enumerate(("stimuli", "still"))
            }
        else:
            measured = rates(net, v, spec["test"], result["tests"])
        if measured != estimates["views"][v][k] or (v, k) in observed:
            raise ValueError("incorrect view or repeated condition")
        observed.add((v, k))
        totals.update(net.counts)
    if rotated:
        from itertools import combinations

        arms = (
            ("fast", "learning", "recall", "cut", "slow", "wide")
            if spread
            else ("point", "neighbors")
        )
        if once:
            arms += ("five", "six", "two", "one", "early", "late")
        expected = {
            (v, arm + "-" + "".join(q))
            for v in TRAIN + TEST
            for arm in arms
            for q in combinations("imcxwghry", 1 if once else 3)
        }
        if set(estimates["means"]) != set(arms):
            raise ValueError("missing treatment group")
        for arm, groups in estimates["means"].items():
            for source, tab in groups.items():
                for f, val in tab.items():
                    if (
                        mean(
                            estimates["views"][v][k][source][f]
                            for v, k in observed
                            if k.startswith(arm + "-")
                        )
                        != val
                    ):
                        raise ValueError("incorrect held-out score")
    else:
        expected = {(v, k) for v in estimates["views"] for k in estimates["means"]}
    if observed != expected:
        raise ValueError("missing graph")
    return dict(totals, graphs=len(rows), offsets=contrast())


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--rotated", action="store_true")
    p.add_argument("--spread", action="store_true")
    p.add_argument("--once", action="store_true")
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates), args.rotated, args.spread, args.once))
