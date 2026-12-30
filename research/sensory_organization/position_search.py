"""An open position-binding calibration with complete training and held-out pairs."""

import json
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from .position import REVISION, capture, check_family, metrics
from .regional_learning import circuit
from .survey import BASE, ring
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29700, 29706))


def variant(
    eye=0.36,
    motor=0.060,
    rate=0.04,
    ratio=0.26,
    lag=1200,
    tau=500.0,
    *,
    layout=None,
    mode="per_contact",
    spreads=(1, 2),
    settings=None,
    **other,
):
    return {
        "lag": lag,
        "layout": (layout or ring(1))
        | {
            "afferent_timing": mode,
            "spread_us": lag * spreads[0],
            "second_spread_us": lag * spreads[1],
            "matched_outputs": True,
        },
        "settings": BASE
        | {
            "eye": eye,
            "horizontal": 0.07,
            "motor": motor,
            "rate": rate,
            "depression": rate * ratio,
            "inner_plastic": False,
            "pair_tau": 15000.0,
            "tau": tau,
            "tau_motor": 9000.0,
        }
        | (settings or {}),
        **other,
    }


def routed(eye=0.30, motor=0.060, *, timing="split", route="via", **other):
    return variant(
        eye,
        motor,
        layout=circuit("core", "side", "inward", route=route, timing=timing),
        settings={"outward": 0.51, "inward": 0.10},
        **other,
    )


def summarize(rows):
    results = {}
    for row in rows:
        points = metrics(row)
        results.setdefault(row["description"]["name"], []).append(points)
    for name, panel in results.items():
        yield {
            "name": name,
            "n": len(panel),
            **{
                k: {
                    f: mean(q[k][f] for q in panel) if v is not None else None
                    for f, v in fields.items()
                }
                for k, fields in panel[0].items()
            },
        }


def series(seeds, plans):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("specify both folder and binary")
    if args.binary:
        cost = collect(
            args.binary, args.folder, seeds, plans, args.jobs, revision=REVISION, runner=capture
        )
        print(json.dumps(cost), flush=True)
        write(
            args.archive,
            assemble(args.folder, seeds, plans, revision=REVISION, checker=check_family),
        )
    data = read(args.archive)
    verify(data, seeds, plans, revision=REVISION, checker=check_family)
    for result in summarize(data):
        print(json.dumps(result), flush=True)


def designs():
    arms = {}
    for tag, fn, eye in (("plain", variant, 0.36), ("relay", routed, 0.34)):
        for rate in (25, 40, 60):
            for ratio in (22, 26, 30):
                arms[f"{tag}-{rate}-{ratio}"] = fn(eye, rate=rate / 1000, ratio=ratio / 100)
        for name, options in {
            "first": {"rule": "first"},
            "last": {"rule": "last"},
            "question-first": {"training": "first_cue", "conditions": ["first_cue", "asked"]},
            "frozen": {"freeze": True},
            "hidden": {"training": "no_question"},
            "variable": {"vary_question": True},
            "percell": {"mode": "per_cell"},
            "short": {"spreads": (1, 1)},
            "long": {"spreads": (2, 2)},
            "faster": {"lag": 600},
            "slower": {"lag": 1800},
            "leak": {"tau": 300.0},
            "integrate": {"tau": 850.0},
            "more": {"turns": 4},
        }.items():
            arms[f"{tag}-{name}"] = fn(eye, **options)
    for h in (2, 4, 8):
        arms[f"h{h}"] = variant(layout=ring(h, 3))
    for t in ("uniform", "interleaved", "reverse"):
        arms["relay-" + t] = routed(0.34, timing=t)
    arms["relay-cut"] = routed(0.34, route="pairs")
    arms["relay-separate"] = routed(0.34, route="separate")
    return arms


if __name__ == "__main__":
    series(SEEDS, designs())
