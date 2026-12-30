"""Rescore raw delayed trials from electrode patterns, without fixed output times."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from struct import pack, unpack

from sensory_organization.audit_temporal import observed, panel
from sensory_organization.trials import read

from .cohort import records

FIELD = 2**128 - 1
VETO = unpack("f", pack("f", 1.2))[0]  # Native f32 in the Rust graph
RESULTS = Path(__file__).with_name("results")


def inputs(events, delay):
    return tuple(events.get(t, 0) & FIELD for t in (1, 2401 + delay, 3601 + delay))


def answer(fired):
    # Ties and silence are distinct. Include spikes even if the image arrived late.
    scores = [(fired >> (608 + 8 * i) & 255).bit_count() for i in range(4)]
    if not any(scores):
        return None
    if scores.count(max(scores)) > 1:
        return -1
    return scores.index(max(scores))


def classroom(network, shift, world, ports, tasks):
    expected = Counter()
    for signals, letters, question in tasks[144:192]:
        target = letters[(question == "g") ^ world]
        demo = 0 if not target else 255 << (8 * ports[target])
        expected[signals, demo] += 1
    actual = Counter()
    for j, trace in enumerate(network["training"], 1):
        events = observed(trace)
        actual[inputs(events, shift), events.get(6201, 0) >> 128 & 0xFFFFFFFF] += 1
        if j % 48 == 0:
            if actual != expected:
                raise ValueError("unbalanced lessons or incorrect teaching pulse")
            actual.clear()
    if len(network["training"]) != 96:
        raise ValueError("wrong number of lessons")


def evaluate(networks, ports, tasks, start, delay):
    one, two, transfer = (defaultdict(list) for _ in range(3))
    total = Counter()
    for world, network in enumerate(networks):
        trials = network["tests"][start : start + 156]
        visits = [*range(72, 144), *range(192, 276)]
        for idx, trial in zip(visits, trials, strict=True):
            expected, letters, question = tasks[idx]
            events = observed(trial)
            if inputs(events, delay) != expected or any(trial["changes"]):
                raise ValueError("incorrect delayed input or learning during probe")
            chosen = (question == "g") ^ world
            vote = events.get(7351, 0) >> 672 & 3
            total["comparison"] += vote == 2**chosen
            fired = 0
            for activity in events.values():
                fired |= activity
            code = fired >> 480 & FIELD
            movement = answer(fired)
            total["gate_active"] += bool(fired >> 192 & 0xFFFFFFFF)
            total["code_active"] += bool(code)
            total["motor_active"] += movement is not None
            correct = code == expected[chosen + 1]
            if letters is None:
                transfer[(idx - 240) // 4].append(correct)
                continue
            goal = letters[chosen]
            hit = movement == ports.get(goal)
            if None in letters:
                total["quiet" if goal is None else "present"] += hit
                total["empty" if goal is None else "routed"] += correct
                one[(idx - 192) // 16, letters[0] or letters[1]].append((hit, correct))
            else:
                total["other_image"] += code == expected[2 - chosen]
                total["second_reads_first"] += chosen == 1 and code == expected[1]
                total["first_empty"] += chosen == 0 and code == 0
                two[(idx - 72) // 24, tuple(sorted(letters))].append((hit, correct))
    if (len(one), len(two), len(transfer)) != (12, 18, 9) or any(
        len(cases) != 8 for group in (one, two, transfer) for cases in group.values()
    ):
        raise ValueError("incomplete joint cases")
    for (view, (a, b)), cases in two.items():
        joint = cases + one[view, a] + one[view, b]
        total["pairs"] += all(hit for hit, exact in cases)
        total["full"] += all(hit for hit, exact in joint)
        total["exact"] += all(exact for hit, exact in joint)
    total["transfer"] = sum(all(cases) for cases in transfer.values())
    return dict(total)


def audit(rows, expected):
    pending = set(product(range(32500, 32524), (0, 600), (0, 1)))
    totals = defaultdict(lambda: defaultdict(Counter))
    counts = Counter()
    engines = set()
    for row in rows:
        meta = row["description"]
        engines.add(meta["engine"])
        seed = meta["seed"]
        tasks = list(panel(seed, True))
        ports = list(range(4))
        random.Random(f"ports/{seed}").shuffle(ports)
        labels = dict(zip("imcx", ports, strict=True))
        networks = [item["response"] for item in row["records"]]
        if len(networks) != 2:
            raise ValueError("need both question meanings")
        for world, network in enumerate(networks):
            cfg = network["timed_visual"]
            offset = cfg["paths"][0] - 2400
            veto = int(cfg["regulator"]["veto"] == VETO)
            name = f"window{offset}-veto{veto}"
            tests = network["tests"]
            if (
                name != meta["name"]
                or network["seed"] != seed
                or cfg["paths"][1] != 3600 + offset
                or cfg["regulator"]["veto"] != VETO * veto
                or (network["cells"], network["contacts"]) != (675, 20160)
                or len(tests) != 625
                or tests[-1]["events"]
                or any(tests[-1]["changes"])
            ):
                raise ValueError("timing, veto, budget or blank mismatch")
            classroom(network, offset, world, labels, tasks)
            counts.update(networks=1, lessons=96, probes=len(tests))
            for trace in network["training"] + tests:
                counts["spikes"] += sum(int(s, 16).bit_count() for t, s in trace["events"])
        pending.remove((seed, offset, veto))
        for index, lag in enumerate((0, 150, 600, 1200)):
            values = evaluate(networks, labels, tasks, index * 156, lag)
            target = expected["starts"][str(seed)]["scores"][name][str(lag)]
            if values != target["counts"]:
                raise ValueError(("different reading", seed, name, lag, values))
            totals[name][str(lag)].update(values)
    if pending or len(engines) != 1 or totals != expected["totals"]:
        raise ValueError("missing starts or inconsistent totals")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path, nargs="?", default=RESULTS / "context-test.jsonl.xz")
    p.add_argument(
        "estimates", type=Path, nargs="?", default=RESULTS / "context-test-estimates.json.gz"
    )
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates)))
