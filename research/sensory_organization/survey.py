"""Open architecture survey on eight new starts, with both block orders and frozen twins."""

import json
from argparse import ArgumentParser
from pathlib import Path

from .measures import describe
from .recruitment import REVISION, ordered
from .recruitment import cases as recruitment
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29026, 29034))
BASE = recruitment()["decay140-ab"]["settings"]
COUNTS = (1, 2, 3, 4, 6, 8, 16)
SHAPES = ("fields", "layers", "clusters", "loop", "center", "fan")


def ring(h, b=0, **other):
    return {"parts": h, "bridges": b, **other}


def basic():
    return {f"h{h}b{b}": ring(h, b) for h in COUNTS for b in ((0,) if h == 1 else (0, 1, 3, 6))}


def topologies():
    labels = {f"label{h}": ring(h, labels_only=True) for h in COUNTS[1:]}
    routes = {
        f"h{h}-{route}": ring(h, 3, route=route)
        for h in (4, 8, 16)
        for route in ("reciprocal", "pairs", "spread")
    }
    shifts = {f"h{h}-regular": ring(h, 0 if h == 1 else 3, regular=True) for h in (1, 4, 16)}
    shapes = {
        f"h{h}-{shape}": ring(h, 0 if h == 1 else 3, tissue=[shape])
        for h in (1, 2, 4)
        for shape in SHAPES
    }
    return basic() | labels | routes | shifts | shapes


def schemes(layouts):
    return {name: {"settings": BASE, "layout": layout} for name, layout in layouts.items()}


def controls():
    return {
        name: {"settings": BASE | opts, "layout": ring(1)}
        for name, opts in {
            "no-inner": {"horizontal": 0.0, "inner_plastic": False},
            "fixed-inner": {"inner_plastic": False},
            "no-motor": {"motor_plastic": False},
            "no-prime": {"prime": 0},
            "no-ltd": {"depression": 0.0},
        }.items()
    }


def cases():
    designs = schemes(topologies()) | controls()
    locked = {"frozen-" + name: spec | {"frozen": [0, 1]} for name, spec in designs.items()}
    return ordered(designs | locked)


def motor_record(value):
    """Collapse partition labels while retaining all motor times, weights and practice counts."""
    return [
        {
            "practice": r["response"]["practice"],
            "stages": [
                (
                    m["change"],
                    [
                        (q["motor"], sum(q["spikes"]), sum(q["late"]), sum(q["inhibitory"]))
                        for q in m["responses"]
                    ],
                )
                for m in r["response"]["series"]
            ],
        }
        for r in value["records"]
    ]


def check_twins(panel):
    reference = motor_record(panel["h1b0"])
    for name, row in panel.items():
        if name.startswith("frozen-"):
            continue
        if name.startswith("label") and motor_record(row) != reference:
            raise ValueError("the label alone changed the circuit")
        control = panel["frozen-" + name]
        for x, y in zip(row["records"], control["records"], strict=True):
            if x["response"]["series"][0] != y["response"]["series"][0]:
                raise ValueError("different initial responses in control")


def audit(data, seeds, variants, revision=REVISION):
    verify(data, seeds, variants, revision=revision)
    for start in range(0, len(data), len(variants)):
        batch = data[start : start + len(variants)]
        for order in ("ab", "ba"):
            panel = {
                r["description"]["name"][:-3]: r
                for r in batch
                if r["description"]["name"].endswith("-" + order)
            }
            check_twins(panel)


def series(description, seeds, variants):
    parser = ArgumentParser(description=description)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--jobs", type=int, default=5)
    args = parser.parse_args()
    if bool(args.binary) != bool(args.folder):
        parser.error("supply both binary and cache directory")
    if args.binary:
        cost = collect(args.binary, args.folder, seeds, variants, args.jobs, revision=REVISION)
        print(json.dumps(cost), flush=True)
        data = assemble(args.folder, seeds, variants, revision=REVISION)
        write(args.archive, data)
    data = read(args.archive)
    audit(data, seeds, variants)
    for r in describe(data):
        print(json.dumps(r), flush=True)


if __name__ == "__main__":
    series(__doc__, SEEDS, cases())
