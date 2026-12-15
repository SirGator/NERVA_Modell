"""E01–06. Each contrast retains paired network and stimulus identifiers."""

import argparse
from itertools import product
from pathlib import Path

from .metrics import evaluate
from .run_small import pilot
from .runner import case, load, save, stage

EXTREMES = (("high", 1, 256, False), ("low", 8, 2048, True))
LAYOUTS = ("RepeatedBranches", "Branches")


def paired(
    label, p, n, scaled=True, arm="full", factor=1.0, seeds=range(101, 107), families=(21, 22), **opts
):
    return [case(label, p, n, scaled, s, f, arm, factor, **opts) for s, f in product(seeds, families)]


def calibrate():
    return [
        spec
        for name, p, n, scaled in EXTREMES
        for l, layout in enumerate(LAYOUTS)
        for k, (arm, fac) in enumerate((("full", 1.0), ("frozen", 0.85), ("frozen", 1.0), ("frozen", 1.15)))
        for spec in paired(f"{name}-{l}-{k}", p, n, scaled, arm, fac, (61, 62), (12, 13), layout=layout)
    ]


def activity(rows):
    q = sum(int(r["queries"]) for r in rows)
    return [sum(int(r[k]) for r in rows) / q for k in ("silent", "saturated")] + [
        sum(int(r["active"]) / int(r["cells"]) for r in rows) / q
    ]


def matching(rows):
    factors = {}
    for name, p, n, scaled in EXTREMES:
        for l, layout in enumerate(LAYOUTS):
            prefix = f"{name}-{l}"

            def measure(k, prefix=prefix):
                return activity([r for r in rows if r["group"] == f"{prefix}-{k}"])

            target = measure(0)
            deviations = [[a - b for a, b in zip(measure(k), target)] for k in (1, 2, 3)]
            index = min(range(3), key=lambda j: (sum(map(abs, deviations[j])), abs(j - 1)))
            factors[prefix] = {
                "factor": (0.85, 1.0, 1.15)[index],
                "target": target,
                "residuals": deviations,
                "accepted": max(map(abs, deviations[index])) <= 0.05,
            }
    return factors


def controls(factors):
    out = []
    for name, p, n, scaled in EXTREMES:
        for l, layout in enumerate(LAYOUTS):
            for arm in ("full", "frozen", "eye", "tissue", "swap", "shuffle", "no_rest", "match"):
                factor = factors[f"{name}-{l}"]["factor"] if arm == "match" else 1.0
                out += paired(f"{name}-{l}-{arm}", p, n, scaled, arm, factor, layout=layout)
    return out


def matrix():
    return [
        r
        for p, n, d in product((1, 2, 4), (256, 512, 1024, 2048), (8, 16, 24))
        for r in paired(f"p{p}n{n}d{d}", p, n, degree=d)
    ]


def contrasts():
    out = []
    for n in (256, 512, 1024, 2048):
        for name, options in (
            ("density", {"degree": n // 64}),
            ("budget", {"degree": 8192 // n}),
            ("space", {"span": (n / 512) ** (1 / 3)}),
            ("fixed", {"layout": "Branches"}),
            ("wide", {"layout": "Branches", "port": n // 4}),
        ):
            out += paired(f"{name}-{n}", 2, n, **options)
    for n in (512, 2048):
        for name, options in (
            ("tiled", {"layout": "TiledBranches"}),
            ("nested", {"layout": "NestedBranches"}),
            ("local", {"local": 1.0}),
            ("random", {"local": 0.0}),
            ("delay1", {"delay": 1000}),
            ("delay3", {"delay": 3000}),
            ("inh10", {"inhibition": 0.1}),
            ("inh30", {"inhibition": 0.3}),
            ("adapt", {"adaptation": 0.4}),
            ("lowdeg", {"degree": 4}),
            ("dense", {"degree": 32}),
        ):
            out += paired(f"{name}-{n}", 2, n, **options)
    return out


def main(root, workers):
    selected = [
        r
        for r in pilot()
        if r["seed"] == 101 and r["family"] == 21 and r["group"] in ("p1n256s0", "p8n2048s1")
    ]
    stage(root / "duplicate", selected, workers)
    for spec in selected:

        def key(stage_name, spec=spec):
            return load(root / stage_name / (spec["id"] + ".json.gz"))["output_sha"]

        if key("pilot") != key("duplicate"):
            raise ValueError("deterministic pilot replay failed")
    for name, design in (
        ("calibration", calibrate),
        ("controls", lambda: controls(load(root / "matching.json"))),
        ("matrix", matrix),
        ("contrasts", contrasts),
    ):
        stage(root / name, design(), workers)
        rows = evaluate(root / name)
        if name == "calibration":
            save(root / "matching.json", matching(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    main(args.folder, args.workers)
