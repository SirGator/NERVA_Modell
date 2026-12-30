"""Explore the effect of partial practice on visual action versus silence."""

import json
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from .lead_time import lead
from .selection import REVISION, capture, check_family, metrics
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29720, 29726))


def variant(program, eye=0.38, ratio=0.26, prefix=2400, gap=1200, **options):
    return lead(eye=eye, ratio=ratio, prefix=prefix, gap=gap, program=program, **options)


def designs():
    arms = {
        f"{kind}-{ratio}": variant(kind, ratio=ratio / 100)
        for kind in ("FF", "SS", "PP", "RR", "YY", "SF", "FS", "PF", "RF", "YF")
        for ratio in (16, 22, 26)
    }
    for t, opts in {
        "mixed": {"mix": True},
        "separate": {"route": "separate"},
        "cut": {"route": "pairs"},
        "freeze": {"freeze": True},
        "cell": {"mode": "per_cell"},
        "uniform": {"timing": "uniform"},
        "interleaved": {"timing": "interleaved"},
        "other": {"prefix": 1200, "gap": 2400},
        "full": {"eye": 0.34, "prefix": 1200},
        "direct": {"relay": False, "eye": 0.51},
    }.items():
        for code in ("SS", "SF"):
            arms[f"{code}-{t}"] = variant(code, ratio=0.22, **opts)
    return arms


def study(seeds, plans):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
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
                    args.binary,
                    args.folder,
                    seeds,
                    plans,
                    args.jobs,
                    revision=REVISION,
                    runner=capture,
                )
            ),
            flush=True,
        )
        write(
            args.archive,
            assemble(args.folder, seeds, plans, revision=REVISION, checker=check_family),
        )
    data = read(args.archive)
    verify(data, seeds, plans, revision=REVISION, checker=check_family)
    results = {name: [] for name in plans}
    for record in data:
        results[record["description"]["name"]].append(metrics(record))
    for k, panel in results.items():
        values = {
            a: {b: mean(x[a][b] for x in panel) for b in fields} for a, fields in panel[0].items()
        }
        print(json.dumps({"name": k, "n": len(panel), **values}))


if __name__ == "__main__":
    study(SEEDS, designs())
