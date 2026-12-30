"""Independently replay and score the fixed-time visual selection archives."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
from math import comb
from pathlib import Path
from statistics import mean

import numpy as np

from .inputs import load
from .temporal_replay import replay
from .trials import read


@cache
def pictures():
    return {k: sum(2**i for i in v) for k, v in load("still").items()}


def observed(record):
    return {t: int(hexes, 16) for t, hexes in record["events"]}


def assert_equal(observed, expected):
    if observed.keys() != expected.keys():
        raise ValueError("inconsistent score fields")
    if any(abs(observed[k] - expected[k]) > 1e-10 for k in observed):
        raise ValueError(("different rates", observed, expected))


def panel(seed, vary, *, book=None):
    if book is None:
        book = pictures()
    views = ("base", "zoom", "font", "zoom2", "joint", "bold")

    def item(v, q, a, b):
        return book[v if vary else "base", q], a, b

    for v in views:
        for a, b in ("im", "cx", "ic", "mx", "ix", "mc"):
            for x, y in ((a, b), (b, a)):
                for q in "wg":
                    yield item(v, q, book[v, x], book[v, y]), (x, y), q
    for v in views:
        for i in "imcx":
            b = book[v, i]
            for a, c in ((b, 0), (0, b)):
                for q in "wg":
                    yield item(v, q, a, c), (i if a else None, i if c else None), q
    for v in views[3:]:
        for a, b in combinations("hry", 2):
            for x, y in ((a, b), (b, a)):
                for q in "wg":
                    yield item(v, q, book[v, x], book[v, y]), None, q
    rng = random.Random(f"visual-noise/{seed}")
    for v in views[3:]:
        a, b = [sum(2**i for i in rng.sample(range(128), 24)) for _ in range(2)]
        for x, y in ((a, b), (b, a)):
            for q in "wg":
                yield item(v, q, x, y), None, q


def action(events):
    # Return the motor group index, None for silence, or -1 for a tie.
    counts = [(events.get(8101, 0) >> (608 + 8 * i) & 255).bit_count() for i in range(4)]
    if not sum(counts):
        return None
    high = max(counts)
    return counts.index(high) if counts.count(high) == 1 else -1


def input_bits(events):
    return tuple(events.get(t, 0) % (1 << 128) for t in (1, 2401, 3601))


def classroom(program, tasks, ports, worlds):
    if any(len(x["training"]) != 48 * len(program) for x in worlds):
        raise ValueError("missing exercise")
    for idx, kind in enumerate(program):
        # "base" and "font" activate the same 24 electrodes for i. The
        # repeated exercise is intentional and must retain its multiplicity.
        stimuli = tasks[:72] if kind == "F" else tasks[144:192]
        singles = defaultdict(list)
        for p, labels, q in stimuli:
            singles[p].append((labels, q))
        for k in range(48 * idx, 48 * (idx + 1)):
            a, b = [observed(x["training"][k]) for x in worlds]
            key = input_bits(a)
            if key != input_bits(b) or not singles.get(key):
                raise ValueError("incorrect or repeated lesson")
            labels, q = singles[key].pop()
            for w, events in enumerate((a, b)):
                slot = int((q == "g") != bool(w))
                label = labels[slot if kind in ("F", "S", "M") else 1 - slot]
                if label and kind == "M":
                    label = {"i": "m", "m": "i", "c": "x", "x": "c"}[label]
                if kind == "P":
                    label = labels[0] or labels[1]
                demo = 0 if label is None else 255 << (ports[label] * 8)
                if events.get(6201, 0) >> 128 & 0xFFFFFFFF != demo:
                    raise ValueError("incorrect teacher")


def scores(row, confirmation, counts, verify_run=replay):
    d = row["description"]
    seed, spec = d["seed"], d["spec"]
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    labels = dict(zip("imcx", ports, strict=True))
    worlds = [r["response"] for r in row["records"]]
    if len(worlds) != 2 or any(len(r["tests"]) != 289 or r["tests"][-1]["events"] for r in worlds):
        raise ValueError("different worlds or blank control")
    tasks = list(panel(seed, spec["vary"]))
    classroom(spec["program"], tasks, labels, worlds)
    for result in worlds:
        counts.update(verify_run(result))
        counts["runs"] += 1
    data = defaultdict(lambda: defaultdict(list))
    for i, (prompt, letters, q) in enumerate(tasks):
        cat = next(
            k
            for end, k in (
                (72, "seen"),
                (144, "new"),
                (192, "single_seen"),
                (240, "single_new"),
                (276, "unfamiliar"),
                (288, "noise"),
            )
            if i < end
        )
        flags = data[cat]
        ok = []
        for w, world in enumerate(worlds):
            events = observed(world["tests"][i])
            if input_bits(events) != prompt:
                raise ValueError("different visual stimulus")
            chosen = int((q == "g") != bool(w))
            copied = (events.get(7901, 0) >> 480) % (1 << 128)
            right = copied == prompt[chosen + 1]
            if letters is None:
                ok.append(right)
                continue
            answer = action(events)
            target = labels.get(letters[chosen])
            if cat.startswith("single"):
                flags["quiet" if target is None else "hit"].append(answer == target)
            else:
                flags["quiet"].append(answer is None)
                flags["tie"].append(answer == -1)
                flags["correct"].append(answer == target)
                flags["routed"].append(right)
            ok.append(answer == target)
        if letters is None:
            flags["paired"].append(all(ok))
        if cat.startswith("single"):
            flags["both"].append(all(ok))
    rates = {}
    for cat, dct in data.items():
        if cat.startswith("single") and not confirmation:
            continue
        result = {k: mean(y) for k, y in dct.items()}
        for name, metric, size in (
            ("correct", "full", 8),
            ("routed", "exact", 8),
            ("paired", "exact", 4),
            ("both", "complete", 4),
        ):
            if name in dct:
                a = dct[name]
                result[metric] = mean(all(a[i : i + size]) for i in range(0, len(a), size))
        rates[cat] = result
    return rates


def audit(rows, estimates, confirmation=False):
    counts = Counter()
    observed = {}
    previous = None
    for row in rows:
        meta = row["description"]
        n, name = str(meta["seed"]), meta["name"]
        if n != previous:
            refs = {}
            previous = n
        if name in ("paired", "no_motor", "no_gate"):
            for w, r in enumerate(row["records"]):
                g, m = r["response"]["weights"]
                if name != "no_gate" and refs.setdefault(("g", w), g) != g:
                    raise ValueError("question contacts changed after freezing motors")
                if name != "no_motor" and refs.setdefault("m", m) != m:
                    raise ValueError(
                        "motor contacts differ across meanings or after freezing questions"
                    )
        values = scores(row, confirmation, counts)
        if name in observed.setdefault(n, {}):
            raise ValueError("repeated run")
        observed[n][name] = values
        ref = estimates["starts"][n][name]
        if ref.keys() != values.keys():
            raise ValueError("missing stage")
        for cat, rates in values.items():
            assert_equal(ref[cat], rates)
    if observed.keys() != estimates["starts"].keys() or any(
        x.keys() != estimates["means"].keys() for x in observed.values()
    ):
        raise ValueError("missing run")
    for key in estimates["means"]:
        for cat, rates in estimates["means"][key].items():
            assert_equal(rates, {k: mean(t[key][cat][k] for t in observed.values()) for k in rates})
    if confirmation:
        idx = np.random.default_rng(20261230).integers(36, size=(99999, 36))
        for key, condition, k, arms in (
            ("timing", "new", "full", ["mixed"]),
            ("learning", "new", "full", ["NS", "SN"]),
            ("unfamiliar", "unfamiliar", "exact", ["no_gate"]),
        ):
            delta = []
            for n in range(30380, 30416):
                t = observed[str(n)]
                delta.append(t["paired"][condition][k] - mean(t[j][condition][k] for j in arms))
            v = estimates["primary"][key]
            bounds = np.quantile(np.array(delta)[idx].mean(axis=1), [0.05 / 6, 1 - 0.05 / 6])
            above = sum(x > 0.05 for x in delta)
            if (
                v["above_minimum"] != above
                or v["binomial_tail"] != sum(comb(36, j) for j in range(37 - above)) / 2**36
                or abs(v["mean"] - mean(delta)) > 1e-10
                or not np.allclose(v["interval"], bounds, rtol=0, atol=1e-10)
            ):
                raise ValueError("primary estimate mismatch")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--confirmation", action="store_true")
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates), args.confirmation))
