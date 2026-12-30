"""Independently recover the learned inhibitory spike trains, actions and intervals."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from math import dist, exp
from pathlib import Path
from statistics import mean

import numpy as np

from .audit_formation import histories, initial, move
from .audit_return import outputs, wiring
from .trials import read


@cache
def coupling(cell, j):
    pre = (cell % 10 * 0.1, cell // 10 % 8 * 0.1, cell // 80 * 0.1)
    post = (j % 8 * 0.1, j // 8 * 0.1, 1.3)
    return exp(-dist(pre, post) / 5)


def verify_inputs(frames, ports, history, gate):
    weights = history["weights"]
    recipients = [608 + 8 * (p - 640) + i for p in ports[2:] for i in range(8)]
    if history["targets"] != [recipients[i ^ (8 if gate.get("cross") else 0)] for i in range(16)]:
        raise ValueError("invalid suppression target")
    sensory = [[weights[32 * j + k] * coupling(916 + k, j) for k in range(32)] for j in range(16)]
    if gate.get("frozen") and any(abs(w - 0.001) > 1e-8 for w in weights):
        raise ValueError("frozen inhibitory input changed")
    memo = {}
    for f in frames:
        spikes = f["before"] + f["after"]
        cues = [(c, t) for c, t in spikes if 916 <= c < 948]
        motor = (
            {(c, t) for c, t in spikes if c in recipients} if gate.get("keep_collateral") else set()
        )
        key = tuple(cues), tuple(sorted(motor))
        if key not in memo:
            # All responses occur before the inhibitory cells leave their 32 ms
            # refractory period. Evaluate only the first crossing on each cell.
            predicted = []
            for j in range(16):
                arrivals = defaultdict(float)
                for c, t in cues:
                    arrivals[t + 1300] += sensory[j][c - 916]
                for c, t in motor:
                    if c == recipients[j]:
                        arrivals[t + 200] += 1.6 * coupling(c, j)
                previous = 0
                level = 0.0
                for t, current in sorted(arrivals.items()):
                    level = level * exp((previous - t) / 4000) + current
                    previous = t
                    if level >= gate["threshold"]:
                        predicted.append((948 + j, t))
                        break
            memo[key] = predicted
        if sorted((c, t) for c, t in spikes if c >= 948) != memo[key]:
            raise ValueError("unexplained inhibitory spike or missing projection")
    return len(memo)


def assess(frames, ports, sensors, policy, context, world, reply, times=(12000, 14000, 16000)):
    if len(frames) != 1 + 2 * len(times):
        raise ValueError("incomplete lamp schedule")
    first = frames[0]
    triggers = [c for c, t in first["before"] if c in ports]
    act = ports.index(triggers[0]) if len(triggers) == 1 and triggers[0] in ports[:2] else None
    goal = policy ^ context ^ world ^ reply
    early = outputs(first, ports)
    works = act == policy and len(early) == 1 and early[0][1] == goal and early[0][0] < 5200
    score = {"early": works, "policy": act == policy}
    for i, t in enumerate(times):
        for opposite in (0, 1):
            test = frames[2 * i + 1 + opposite]
            if first["before"] != test["before"] or [x for x in first["after"] if x[1] < t] != [
                x for x in test["after"] if x[1] < t
            ]:
                raise ValueError("future intervention changed earlier events")
            lamp = None if act is None else act ^ context ^ world ^ opposite
            if test["lamp"] != lamp or test["action"] != act:
                raise ValueError("incorrect world transition")
            if {c for c, ts in test["after"] if ts == t and 916 <= c < 948} != (
                set() if lamp is None else sensors[lamp]
            ):
                raise ValueError("lamp did not emit after recovery")
            v = outputs(test, ports)
            if opposite:
                score[f"{t}-switch"] = (
                    works and v[:-1] == early and v[-1][1] != goal and t <= v[-1][0] <= t + 2500
                )
            else:
                score[f"{t}-quiet"] = works and v == early
        score[f"{t}-exact"] = score[f"{t}-switch"] and score[f"{t}-quiet"]
    score["sequence"] = all(score[f"{t}-exact"] for t in times)
    return score


def audit(rows, estimates, confirmation=False, *, boundary=False, late=False):
    times = (10640, 10641, 10840, 10841, 12000) if boundary else (12000, 14000, 16000)
    if late:
        times = (11240, 11241, 11440, 11441, 12000)
    n = 24 * (1 + 2 * len(times))
    found = set()
    counts = Counter()
    tables = defaultdict(list)
    current = None
    for row in rows:
        meta = row["description"]
        spec, seed, name = meta["spec"], meta["seed"], meta["name"]
        ports, sensors = wiring(seed)
        if current != seed:
            growth = {}
            current = seed
        if (seed, name) in found:
            raise ValueError("duplicate")
        found.add((seed, name))
        arm = name.rsplit("-", 2)[0] if confirmation else name
        raw = [entry["response"]["forecast"] for entry in row["records"]]
        batches = [r["batches"][0]["tests"] for r in raw]
        if (
            spec["test_times"] != list(times)
            or len(batches) != 2
            or any(len(b) != n + 5 for b in batches)
        ):
            raise ValueError("incomplete test batch")
        for r, tests in zip(raw, batches, strict=True):
            counts["inhibitory_histories"] += verify_inputs(
                tests, ports, r["reply"]["inhibition"], spec["response"]["inhibition"]
            )
            counts["inhibitory_checks"] += len(tests) * 16
            if "formation" in r:
                rule = spec["forecast"]["formation"]["rule"]
                g = r["formation"]
                trace = histories(seed, g["observed"], rule == "shuffle")
                k = rule, tuple(map(tuple, trace))
                if k not in growth:
                    growth[k] = move(seed, rule, 32, trace)
                if (
                    trace != g["used"]
                    or g["before"] != initial(seed)
                    or growth[k] != (g["after"], g["accepted"])
                ):
                    raise ValueError("inconsistent formation")
                counts["graphs"] += 1
        for stage, begin in (("seen", 0), ("new", 12)):
            flags = defaultdict(list)
            for i in range(begin, begin + 12):
                pair = [
                    assess(
                        batch[i:n:24],
                        ports,
                        sensors,
                        int(i % 4 >= 2) ^ spec["swap"],
                        i % 2,
                        w,
                        spec["response"]["rule"],
                        times,
                    )
                    for w, batch in enumerate(batches)
                ]
                for k, v in pair[0].items():
                    flags[k].append(v and pair[1][k])
                counts["paired"] += 1
            rates = {k: mean(x) for k, x in flags.items()}
            for k in ("early", "sequence"):
                rates[k + "_all"] = mean(all(flags[k][j : j + 4]) for j in (0, 4, 8))
            rates["false_alarm"] = mean(
                len(outputs(q, ports)) > 0 for batch in batches for q in batch[-5:-1]
            )
            ref = estimates["starts"][str(seed)][name][stage]
            if set(ref) != set(rates) or any(abs(v - ref[k]) > 1e-10 for k, v in rates.items()):
                raise ValueError((seed, name, stage))
            counts["estimates"] += len(rates)
            if stage == "new":
                tables[seed, arm].append(rates["sequence"])
    if found != {(int(n), k) for n, r in estimates["starts"].items() for k in r}:
        raise ValueError("incomplete raw data")
    if confirmation:
        idx = np.random.default_rng(20261230).integers(32, size=(99999, 32))
        for key, a, b in (
            ("learning", "local", "frozen"),
            ("motor", "local", "feedback"),
            ("growth", "formed", "shuffle"),
        ):
            delta = []
            for s in range(30320, 30352):
                if len(tables[s, a]) != 4 or len(tables[s, b]) != 4:
                    raise ValueError("different starts or mappings")
                delta.append(mean(tables[s, a]) - mean(tables[s, b]))
            v = estimates["primary"][key]
            bounds = np.quantile(np.array(delta)[idx].mean(axis=1), [0.05 / 6, 1 - 0.05 / 6])
            if abs(mean(delta) - v["mean"]) > 1e-10 or not np.allclose(
                v["interval"], bounds, rtol=0, atol=1e-10
            ):
                raise ValueError("inconsistent primary interval")
    return dict(counts, runs=2 * len(found))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--confirmation", action="store_true")
    group.add_argument("--boundary", action="store_true")
    group.add_argument("--late", action="store_true")
    args = p.parse_args()
    print(
        audit(
            read(args.archive),
            read(args.estimates),
            args.confirmation,
            boundary=args.boundary,
            late=args.late,
        )
    )
