"""Independently match native trigger trains across counterfactual lamp trials."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from .trials import read


def wiring(seed):
    ports = list(range(4))
    sensors = list(range(916, 948))
    random.Random(f"ports/{seed}").shuffle(ports)
    random.Random(f"senses/{seed}").shuffle(sensors)
    return [640 + p for p in ports], [set(sensors[:16]), set(sensors[16:])]


def outputs(frame, ports, lo=3301, hi=64000):
    return sorted(
        (t, ports.index(i) - 2) for i, t in frame["after"] if i in ports[2:] and lo <= t <= hi
    )


def match(frames, ports, sensors, policy, context, world, rule):
    """Use complete event streams. An ambiguous movement makes the trial fail."""
    base = frames[0]
    triggers = [c for c, t in base["before"] if c in ports]
    act = ports.index(triggers[0]) if len(triggers) == 1 and triggers[0] in ports[:2] else None
    goal = policy ^ context ^ world ^ rule
    times = [None, 5200, 5200, 7000, 7000][: len(frames)]
    exact = act == policy
    if len(frames) not in (4, 5):
        raise ValueError("unexpected number of trajectories")
    first = outputs(base, ports, 3301, 5199)
    for j, (at, frame) in enumerate(zip(times, frames, strict=True)):
        flip = j in (2, 3)
        if base["before"] != frame["before"] or frame["action"] != act:
            raise ValueError("changed earlier movement")
        lamp = None if act is None else act ^ context ^ world ^ int(flip)
        if frame["lamp"] != lamp:
            raise ValueError("outcome does not follow movement")
        if at:
            if [x for x in frame["after"] if x[1] < at] != [x for x in base["after"] if x[1] < at]:
                raise ValueError("intervention changed an earlier event")
            emitted = {c for c, t in frame["after"] if t == at and c >= 916}
            # The same cells predict and sense. An earlier spike blocks a second
            # emission during their 2,500 µs absolute refractory period.
            blocked = {c for c, t in base["before"] + base["after"] if 0 < at - t < 2500}
            if emitted != (set() if lamp is None else sensors[lamp] - blocked):
                raise ValueError("incorrect sensory feedback")
        events = outputs(frame, ports)
        if (
            len(events) != (2 if flip else 1)
            or events[0][1] != goal
            or events[0][0] > 5199
            or flip
            and (events[-1][1] == goal or not at <= events[-1][0] <= at + 2500)
        ):
            exact = False

    def in_window(j):
        return [v for _, v in outputs(frames[j], ports, times[j], times[j] + 2500)]

    early = act == policy and [v for _, v in first] == [goal]
    stable = early and in_window(1) in ([], [goal])
    late = act == policy and in_window(2) == [1 - goal]
    delayed = early and in_window(3) == [1 - goal]
    out = {
        "early": early,
        "stable": stable,
        "late": late,
        "changed": early and late,
        "delayed": delayed,
        "policy": act == policy,
        "quiet": not first,
        "conflict": len(first) > 1,
        "mistake": len(first) == 1 and first[0][1] != goal,
        "specific": stable and late and delayed,
    }
    if len(frames) == 5:
        out["sequence"] = exact
    return out


def audit(rows, estimates, confirmation=False):
    totals = Counter()
    cases = set()
    by_arm = defaultdict(list)
    for row in rows:
        meta = row["description"]
        n, key = meta["seed"], meta["name"]
        if (n, key) in cases:
            raise ValueError("duplicate")
        cases.add((n, key))
        ports, sensors = wiring(n)
        swap = meta["spec"]["swap"]
        rule = meta["spec"]["response"]["rule"]
        if confirmation:
            arm, a, b = key.split("-")
            if (int(a), int(b)) != (swap, rule):
                raise ValueError("motor assignment mismatch")
        worlds = [r["response"]["forecast"]["batches"][0]["tests"] for r in row["records"]]
        blocks = 5 if confirmation else 4
        if len(worlds) != 2 or any(len(w) != 24 * blocks + 5 for w in worlds):
            raise ValueError("missing world or panel")
        false = mean(len(outputs(x, ports, 3301, 5199)) == 1 for w in worlds for x in w[-5:-1])
        for stage, begin in (("seen", 0), ("new", 12)):
            flags = defaultdict(list)
            for i in range(begin, begin + 12):
                a, b = (
                    match(
                        t[i : 24 * blocks : 24],
                        ports,
                        sensors,
                        swap ^ int(i % 4 >= 2),
                        i % 2,
                        w,
                        rule,
                    )
                    for w, t in enumerate(worlds)
                )
                for k, v in a.items():
                    flags[k].append(
                        mean([v, b[k]]) if k in ("quiet", "conflict", "mistake") else v and b[k]
                    )
                totals["paired"] += 1
                totals["pre_feedback"] += 2 * (blocks - 1)
            rates = {k: mean(values) for k, values in flags.items()}
            rates["false_alarm"] = false
            for field in ("early", "specific", "sequence"):
                if field in flags:
                    rates[field + "_all"] = mean(
                        all(flags[field][i : i + 4]) for i in range(0, 12, 4)
                    )
            ref = estimates["starts"][str(n)][key][stage]
            if set(ref) != set(rates) or any(abs(v - ref[k]) > 1e-10 for k, v in rates.items()):
                raise ValueError((n, key, stage, rates, ref))
            totals["checks"] += len(ref)
            if confirmation and stage == "new":
                by_arm[n, arm].append(rates["sequence"])
    if cases != {(int(n), k) for n, r in estimates["starts"].items() for k in r}:
        raise ValueError("unmatched estimates")
    if confirmation:
        draws = np.random.default_rng(20261230).integers(32, size=(99999, 32))
        for arm in ("mixed_exposure", "mixed_reply"):
            delta = []
            for n in range(30200, 30232):
                if len(by_arm[n, "base"]) != 4 or len(by_arm[n, arm]) != 4:
                    raise ValueError("missing motor assignment")
                delta.append(mean(by_arm[n, "base"]) - mean(by_arm[n, arm]))
            ref = estimates["primary"][arm]
            bounds = np.quantile(np.array(delta)[draws].mean(axis=1), [0.0125, 0.9875])
            if abs(ref["mean"] - mean(delta)) > 1e-10 or not np.allclose(
                ref["interval"], bounds, rtol=0, atol=1e-10
            ):
                raise ValueError("inconsistent main contrast")
    return dict(totals, runs=2 * len(rows))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--confirmation", action="store_true")
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates), args.confirmation))
