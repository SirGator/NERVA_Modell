"""Compare sensory calibration rules with their matched plasticity controls."""

import json
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from .calibration import TIMINGS, assigned, record
from .calibration import sample as impulses
from .measures import pairs
from .recruitment import ordered
from .regional_survey import combination
from .selection import REVISION
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29900, 29906))
MODES = (
    "free",
    "onset",
    "onsetcontrol",
    "pair",
    "paircontrol",
    "early",
    "earlycontrol",
    "shift",
    "both",
    "back",
    "oracle",
    "all",
)


def study_plan(seed, calibrations, modes, native=False):
    arms = {}
    if any(calibrations[t]["initial"] != calibrations[TIMINGS[0]]["initial"] for t in TIMINGS):
        raise ValueError("orientation changed contacts")
    for t in TIMINGS:
        masks = assigned(seed, t, calibrations[t])
        for mode in modes:
            spec = combination(timing=t)
            if native and mode in ("onset", "pair"):
                spec["calibration"] = {"parts": [2, 3], "inputs": impulses(seed), "rule": mode}
            elif masks[mode]:
                spec["intervention"] = {
                    "practice": True,
                    "baseline": True,
                    "contacts": masks[mode],
                    "at": [],
                }
            arms[t + "-" + mode] = spec
    return ordered(arms)


def acquire(args, seeds, modes, revision=REVISION, native=False):
    archive = []
    costs = []
    for s in seeds:
        probes = {t: record(args.binary, s, t) for t in TIMINGS}
        plans = study_plan(s, probes, modes, native)
        costs.append(collect(args.binary, args.folder, [s], plans, args.jobs, revision=revision))
        rows = assemble(args.folder, [s], plans, revision=revision)
        archive.append({"seed": s, "calibration": probes, "trials": rows})
    print(
        json.dumps({k: sum(r[k] for r in costs) for k in ("complete", "executed", "wall", "cpu")}),
        flush=True,
    )
    return archive


def check(archive, seeds, modes, revision=REVISION, native=False):
    engine = set()
    sample = {}
    for s, x in zip(seeds, archive, strict=True):
        if x["seed"] != s:
            raise ValueError("different starts")
        plans = study_plan(s, x["calibration"], modes, native)
        rows = x["trials"]
        verify(rows, [s], plans, revision=revision)
        masks = {t: assigned(s, t, x["calibration"][t]) for t in TIMINGS}
        bases = {}
        for q in rows:
            desc = q["description"]
            engine.add(desc["engine"])
            tag = desc["spec"]["layout"]["timing"]
            if "calibration" in desc["spec"]:
                rule = desc["spec"]["calibration"]["rule"]
                if any(r["response"]["calibrated"] != masks[tag][rule] for r in q["records"]):
                    raise ValueError(
                        "native contact selection differs from the pre-training spike audit"
                    )
            before = q["records"][0]["response"]["series"][0]
            if bases.setdefault(tag, before) != before:
                raise ValueError("different responses before any learning")
        stats = pairs(rows)
        data = {}
        for mode in modes:
            records = []
            for t in TIMINGS:
                m = masks[t]
                oracle = set(m["oracle"])
                ids = set(m[mode])
                records.append(
                    stats[t + "-" + mode][s]
                    | {
                        "contacts": len(ids),
                        "overlap": len(ids & oracle),
                        "expected": len(oracle),
                        "coverage": len(ids & oracle) / len(oracle),
                        "false": len(ids - oracle),
                    }
                )
            data[mode] = {k: mean(v[k] for v in records) for k in records[0]}
        sample[str(s)] = data
    if len(engine) != 1:
        raise ValueError("mixed or missing binaries")
    return sample


def run(seeds, modes, report, *, revision=REVISION, native=False):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    p.add_argument("--estimates", required=True, type=Path)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("specify both folder and binary")
    if args.binary:
        write(args.archive, acquire(args, seeds, modes, revision, native))
    estimates = report(check(read(args.archive), seeds, modes, revision, native))
    write(args.estimates, estimates)
    print(json.dumps(estimates.get("primary", list(estimates))))


if __name__ == "__main__":
    run(SEEDS, MODES, lambda starts: {"starts": starts})
