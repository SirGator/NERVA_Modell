"""Open study of visual action consequences, including late signals and equal exposure controls."""

import json
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from .forecast import REVISION, capture, check_family, metrics, topology
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(30010, 30016))


def designs():
    base = topology()
    return {
        "base": base,
        "single": topology(1),
        "four": topology(4),
        "eight": topology(8),
        "sixteen": topology(16),
        "reverse": base | {"swap": 1},
        "one_spike": topology(actuation=1.1),
        "three_spikes": topology(actuation=0.37),
        "mass42": topology(mass=4.2),
        "mass62": topology(mass=6.2),
        "weak": topology(vision=0.10, movement=0.118, mass=6.2),
        "long": topology(integration=3600.0),
        "mixed": topology(bundle=False),
        "mixed_stronger": topology(bundle=False, vision=0.145, movement=0.15),
        "late_training": topology(copy_delay=10400),
        "inputs_learn": topology(learn_inputs=True),
        "no_prime": topology(prime=False),
        "frozen": topology(frozen=True),
        "no_context": base | {"no_context": True},
        "scrambled": base | {"scrambled": True},
        "jitter": base | {"feedback": [3450, 3650, 3850, 4050]},
        "wide": base | {"feedback": [3450, 3700, 4050, 4450]},
    }


def run(seeds, plans, analyze, rev=REVISION, runner=capture, checker=check_family):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--estimates", required=True, type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("specify both folder and binary")
    if args.binary:
        print(
            json.dumps(
                collect(
                    args.binary, args.folder, seeds, plans, args.jobs, revision=rev, runner=runner
                )
            ),
            flush=True,
        )
        write(args.archive, assemble(args.folder, seeds, plans, revision=rev, checker=checker))
    data = read(args.archive)
    verify(data, seeds, plans, revision=rev, checker=checker)
    report = analyze(data)
    write(args.estimates, report)
    for k, row in report["means"].items():
        print(json.dumps({"name": k, **row}))


def describe(data):
    starts = {}
    for row in data:
        d = row["description"]
        starts.setdefault(str(d["seed"]), {})[d["name"]] = metrics(row)
    first = next(iter(starts.values()))
    means = {
        k: {
            test: {key: mean(r[k][test][key] for r in starts.values()) for key in fields}
            for test, fields in tests.items()
        }
        for k, tests in first.items()
    }
    return {"starts": starts, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe)
