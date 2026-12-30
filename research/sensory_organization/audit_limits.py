"""Independently replay clock and image interventions, including off-time spikes."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from statistics import mean

import numpy as np

from .audit_temporal import action, assert_equal, observed
from .inputs import load
from .temporal_replay import crossing, relay, replay, route, unpack, wiring
from .trials import read


def frozen(result, records, times):
    """Check all test spikes. Group only by presentation times, never by label."""
    cfg = result["timed_visual"]
    weights = [np.asarray(x).reshape(32, 128).T for x in result["weights"]]
    decay, bins = wiring(result["seed"])
    actual = unpack({"training": [], "tests": records})
    expected = {}
    empty = np.zeros((len(records), 640), dtype=np.uint8)

    def add(t, start, x):
        if not x.any():
            return
        if t not in expected:
            expected[t] = np.zeros_like(empty)
        expected[t][:, start : start + x.shape[1]] = x

    if any(v["changes"] != [0, 0] for v in records):
        raise ValueError("plastic inspection")
    eye = {t: actual.get(t, empty)[:, :128] for t in times}
    burst = {t + 150: (x @ bins) > 0 for t, x in eye.items()}
    for t, x in eye.items():
        add(t, 0, x)
        add(t + 150, 160, burst[t + 150])
    support = {t: x @ (decay[:128, 192:224] * weights[0]) for t, x in eye.items()}
    gates = route(cfg, decay, eye, burst, empty[:, :32], support)
    for t, x in gates.items():
        add(t, 192, x)
    images = relay(cfg, decay, eye, gates)
    ready = True
    motor = {}
    for t, x in sorted(images.items()):
        add(t, 224, x)
        code = (x[:, :128] | x[:, 128:]) & ready
        ready = ~code & ready
        add(t + 200, 480, code)
        motor[t + 400] = code @ (decay[480:608, 608:640] * weights[1])
    if motor and max(motor) - min(motor) >= 10600:
        raise ValueError("motor response outside a single refractory window")
    limits = np.tile(np.linspace(cfg["low"], cfg["high"], 8), 4)
    for t, x in crossing(motor, limits, 600.0).items():
        add(t, 608, x)
    for t in actual.keys() | expected.keys():
        if not np.array_equal(actual.get(t, empty), expected.get(t, empty)):
            mismatch = np.argwhere(actual.get(t, empty) != expected.get(t, empty))
            raise ValueError(("frozen spike mismatch", t, mismatch[0].tolist()))
    return Counter(episodes=len(records), spikes=sum(int(x.sum()) for x in expected.values()))


def schedule(name):
    if name.startswith(("shift_", "first_", "second_")):
        which, t = name.split("_")
        return (
            1,
            2401 + (int(t) if which != "second" else 0),
            3601 + (int(t) if which != "first" else 0),
        )
    return (1, 2401, 3601)


@cache
def bank(moving):
    return {k: sum(2**i for i in v) for k, v in load("stimuli" if moving else "still").items()}


def score(seed, tests, case):
    times = schedule(case)
    qbook = bank(case in ("cursor_q", "cursor_both"))
    symbols = bank(case in ("cursor_image", "cursor_both"))
    query_view = case if case in ("zoom", "font", "zoom2", "joint", "bold") else "base"
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    totals = defaultdict(list)
    for j in range(72):
        view = ("zoom2", "joint", "bold")[j // 24]
        pair = ("im", "cx", "ic", "mx", "ix", "mc")[j // 4 % 6]
        if j % 4 > 1:
            pair = pair[::-1]
        q = "wg"[j % 2]
        shown = [
            0 if case == "blank_q" else qbook[query_view, q],
            *(symbols[view, k] for k in pair),
        ]
        for w, series in enumerate(tests):
            r = observed(series[j])
            field = [r.get(t, 0) % (1 << 128) for t in times]
            if field != shown:
                raise ValueError("unplanned presentation")
            bits = 0
            for b in r.values():
                bits |= b
            v = action({8101: bits})
            side = (j % 2) ^ w
            code = bits >> 480 & ((1 << 128) - 1)
            gates = bits >> 192 & 0xFFFFFFFF
            totals["quiet"].append(v is None)
            totals["tie"].append(v == -1)
            totals["on"].append((gates >> (16 * side) & 65535).bit_count() / 16)
            totals["off"].append((gates >> (16 - 16 * side) & 65535).bit_count() / 16)
            totals["correct"].append(v == ports["imcx".index(pair[side])])
            totals["routed"].append(code == shown[side + 1])
            totals["empty"].append(not gates and not code and v is None)
    rates = {k: mean(y) for k, y in totals.items() if k != "empty"}
    for k, j in (("correct", "full"), ("routed", "exact"), ("empty", "silent")):
        rates[j] = mean(all(totals[k][i : i + 8]) for i in range(0, 144, 8))
    return rates


def cases():
    return [
        "base",
        "zoom",
        "font",
        "zoom2",
        "joint",
        "bold",
        "cursor_q",
        "cursor_image",
        "cursor_both",
        "blank_q",
        *(f"shift_{j}" for j in (-600, -400, -200, -100, -50, 50, 100, 200, 400, 600)),
        "first_-200",
        "first_200",
        "second_-200",
        "second_200",
    ]


def audit(rows, estimates):
    counts = Counter()
    seen = set()
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        if (n, k) in seen:
            raise ValueError("repeated run")
        seen.add((n, k))
        worlds = [r["response"] for r in row["records"]]
        for r in worlds:
            if len(r["tests"]) != 1729 or r["tests"][-1] != {"changes": [0, 0], "events": []}:
                raise ValueError("invalid test series")
            counts.update(replay(r | {"tests": r["tests"][-1:]}))
            counts["runs"] += 1
        for i, key in enumerate(cases()):
            batch = [world["tests"][72 * i : 72 * i + 72] for world in worlds]
            for r, b in zip(worlds, batch, strict=True):
                counts.update(frozen(r, b, schedule(key)))
            assert_equal(score(n, batch, key), estimates["starts"][str(n)][k][key])
            counts["rates"] += 10
    if seen != {(int(n), k) for n, t in estimates["starts"].items() for k in t}:
        raise ValueError("missing run")
    for k, d in estimates["means"].items():
        for stage, rates in d.items():
            assert_equal(
                rates,
                {q: mean(x[k][stage][q] for x in estimates["starts"].values()) for q in rates},
            )
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates)))
