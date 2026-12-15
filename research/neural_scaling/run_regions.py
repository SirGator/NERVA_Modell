"""Exploratory E07–11. Locations, memory and development after the locked screen."""

import argparse
from pathlib import Path
from statistics import median

from .metrics import evaluate
from .run_screening import paired
from .runner import LAB, base, load, meter, stage


def regional():
    def group(name, n=512, **opts):
        return paired(name, 2, n, seeds=range(401, 409), families=(51, 52, 53), **opts)

    out = group("base")
    for j in range(5):
        out += group(f"shift{j}", shift=32, depth=(j - 2) * 0.4)
    out += (
        group("larger", 640)
        + group("relay", 640, shift=128, depth=-0.4)
        + group("other", 640, shift=128, depth=0.4)
    )
    for strategy in ("fixed", "random", "active"):
        out += group(strategy, schedule={"growth": strategy})
    for label, arm, opts in [
        ("once", "full", {"passes": 1}),
        ("many", "full", {"passes": 6}),
        ("long", "full", {"quiet": 8}),
        ("restless", "no_rest", {}),
        ("permute", "shuffle", {}),
        ("reverse", "swap", {}),
        ("fixed_weights", "frozen", {}),
    ]:
        out += group(label, arm=arm, schedule=opts)
    for arm in ("full", "frozen", "eye", "tissue", "swap", "shuffle", "no_rest"):
        out += group("strong-" + arm, arm=arm, weight=0.56)
    return out


def vm_cases():
    from sensory_field.inputs import read as old

    data = old(LAB / "sensory_field/results/still.json.gz")[1]
    packets = [data[v, k] for v in ("base", "zoom") for k in "imcxwg"]
    scale = 1 / median(t for s in (51, 52) for t in meter(base(8, 512, s), packets))
    out = []
    for group, arm in [
        ("base", "full"),
        ("gain", "full"),
        ("frozen", "frozen"),
        ("legacy", "legacy"),
        ("swap", "swap"),
        ("alone", "unpaired"),
        ("down", "full"),
        ("matched", "full"),
        ("relay", "full"),
        ("other", "full"),
    ]:
        schedule = {"context": True, "lesion": {"down": True, "matched": False}.get(group)}
        more = group in ("relay", "other")
        cases = paired(
            group,
            8,
            640 if more else 512,
            arm=arm,
            factor=1 if arm == "legacy" else scale,
            seeds=range(501, 507),
            families=(71, 72, 73, 74),
            port=128 if arm == "legacy" else 64,
            gain=group == "gain",
            shift=128 if more else 0,
            depth={"relay": -0.4, "other": 0.4}.get(group, 0.0),
            schedule=schedule,
        )
        out += cases
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--bank", type=Path)
    args = parser.parse_args()
    folder = args.folder
    if not (folder / "replicate/scores.csv").exists():
        parser.error("run and evaluate the locked grid first")
    bank = load(args.bank) if args.bank else None
    tests = vm_cases() if bank else regional()
    target = folder / ("debian" if bank else "regions")
    stage(target, tests, args.workers, bank)
    evaluate(target, bank)
