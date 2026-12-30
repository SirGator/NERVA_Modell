"""Cross-check a buffered timing study from raw addresses, impulse times and voltages."""

import random
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal, classroom, observed, panel
from sensory_organization.trials import read

from .audit_omission import joint
from .clock_replay import FIELD, audit_practice, direct, split

IDS = (*range(72, 144), *range(192, 276))


def timecourse(seed, index, key, cues):
    result = {1: cues[0]}
    rng = random.Random(f"clock/{key}/{seed}/{index}")
    for slot, input_mask in enumerate(cues[1:]):
        if not input_mask:
            continue
        t = 2401 + 1200 * slot
        if key == "nominal":
            result[t] = input_mask
        elif key == "outside":
            result[t + (-500, 500)[index % 2]] = input_mask
        elif key == "corners":
            result[t + (-400, 400)[((index + seed) // (1 << slot)) % 2]] = input_mask
        elif key == "offset":
            result[t + rng.randint(-400, 400)] = input_mask
        elif key == "scatter":
            for cell in range(128):
                if input_mask >> cell & 1:
                    at = t + rng.randint(-400, 400)
                    result[at] = result.get(at, 0) | (1 << cell)
        elif key == "spread":
            rng.randrange(9)
            for cell in range(128):
                if input_mask >> cell & 1:
                    at = t + 100 * (rng.randrange(9) - 4)
                    result[at] = result.get(at, 0) | (1 << cell)
        else:
            raise ValueError("unexpected perturbation")
    return result


def summarize(n, tests, tasks):
    worlds = []
    hidden = Counter()
    for w, series in enumerate(tests):
        reduced = {}
        for i, r in series.items():
            total = 0
            for b in r.values():
                total |= b
            code = (total >> 480) & FIELD
            motor = (total >> 608) & 0xFFFFFFFF
            reduced[i] = {
                "events": [[7901, format(code << 480, "x")], [8101, format(motor << 608, "x")]]
            }
            if i >= 240:
                stimulus, _, q = tasks[i]
                target = int((q == "g") != bool(w))
                hidden[i // 4] += code == stimulus[1 + target]
        worlds.append({"response": {"tests": reduced}})
    if len(hidden) != 9:
        raise ValueError("missing untrained tests")
    rates = joint({"description": {"seed": n}, "records": worlds})
    rates["transfer"] = sum(z == 8 for z in hidden.values()) / 9
    return rates


def evidence(item, counts):
    d = item["description"]
    spec = d["spec"]
    seed = d["seed"]
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    tasks = list(panel(seed, True))
    controls = []
    phases = {k: [{}, {}] for k in spec["modes"]}
    match = Counter()
    opening = Counter()
    for w, r in zip((0, 1), item["records"], strict=True):
        z = r["response"]
        clock = z["timed_visual"].get("clock")
        if len(z["tests"]) != 156 * len(phases) + 1 or z["tests"][-1] != {
            "changes": [0, 0, 0],
            "events": [],
        }:
            raise ValueError("empty input or wrong probe count")
        earlier, data, charge = audit_practice(z)
        controls.append(data)
        counts["runs"] += 1
        counts["updates"] += earlier["updates"]
        counts["weights"] += earlier["weights"]
        counts["boundaries"] += earlier["boundaries"]
        counts["episodes"] += len(z["tests"]) + len(z["training"])
        counts["spikes"] += sum(
            int(b, 16).bit_count()
            for k in ("training", "tests")
            for p in z[k]
            for t, b in p["events"]
        )
        verify = direct(z, charge)
        for j, key in enumerate(phases):
            for m, i in enumerate(IDS):
                trial = z["tests"][j * 156 + m]
                if trial["changes"] != [0, 0, 0]:
                    raise ValueError("test update")
                external, inside = split(trial, clock)
                cues = tasks[i][0]
                if external != timecourse(seed, i, key, cues):
                    raise ValueError("altered electrode history")
                delivered = {at: b & FIELD for at, b in inside.items() if b & FIELD}
                opening[key] += delivered == timecourse(seed, i, "nominal", cues)
                if inside == observed(data["tests"][m]):
                    match[key] += 1
                else:
                    verify(inside)
                    counts["different"] += 1
                phases[key][w][i] = inside
    classroom("SS", tasks, dict(zip("imcx", ports, strict=True)), controls)
    result = {
        k: summarize(seed, outputs, tasks)
        | {"aligned": opening[k] / 312, "identical": match[k] / 312}
        for k, outputs in phases.items()
    }
    for c in controls:
        c["timed_visual"].pop("clock", None)
    return result, controls


def audit(rows, x, seeds, names):
    todo = {(n, k) for n in seeds for k in names}
    counts = Counter()
    references = {}
    for item in rows:
        meta = item["description"]
        n, k = meta["seed"], meta["name"]
        todo.remove((n, k))
        scores, reference = evidence(item, counts)
        if references.setdefault(n, reference) != reference:
            raise ValueError("different nominal circuit or acquisition")
        stored = x["starts"][str(n)][k]
        if set(stored) != set(scores):
            raise ValueError("missing perturbation")
        for t, values in scores.items():
            assert_equal(stored[t], values)
    if todo or not counts["runs"]:
        raise ValueError("incomplete study")
    for k, outcomes in x["means"].items():
        for key, facts in outcomes.items():
            assert_equal(
                {m: mean(s[k][key][m] for s in x["starts"].values()) for m in facts}, facts
            )
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(
        audit(
            read(a.archive),
            read(a.estimates),
            range(30920, 30924),
            ("direct", "buffer", "brief", "lower"),
        )
    )
