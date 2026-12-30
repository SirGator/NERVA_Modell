"""Silence matched early or late sources to the same slow recipients in mixed regions."""

import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from statistics import mean

from .estimates import estimate
from .matching import REVISION, TIMES, select, verify_mask
from .regional_learning import allow
from .regional_survey import combination
from .timing import pair_metrics
from .trials import assemble, capture, check_family, collect, read, verify, write

PILOT = list(range(29082, 29088))
MODES = ("learning", "fixed")
INDICES = ("early", "late")
STAGES = ("00", "01", "10", "11")
FIELDS = (
    "both",
    "acquire",
    "kept",
    "old",
    "new",
    "tie",
    "silent",
    "side",
    "core",
    "accuracy",
    "weight",
)


def designs():
    return {
        f"{t}-{mode}-{practice}-{source}-{first}": {
            "timing": t,
            "mode": mode,
            "practice": practice,
            "source": source,
            "first": first,
        }
        for t, mode, practice, source, first in product(TIMES, MODES, (0, 1), INDICES, (0, 1))
    }


def materialize(mask, d):
    t = d["timing"]
    spec = combination(timing=t)
    if d["mode"] == "fixed":
        spec["layout"]["learning"] = allow("core", "inward", "peer")
    chosen = INDICES.index(d["source"])
    spec["first"] = d["first"]
    spec["intervention"] = {
        "at": [36, 72],
        "practice": bool(d["practice"]),
        "contacts": sorted(row[chosen] for row in mask[t]["pairs"]),
    }
    return spec


def runner(masks, fn):
    def call(seed, spec, *args):
        return fn(seed, materialize(masks[str(seed)], spec), *args)

    return call


def collect_data(binary, folder, seeds, jobs):
    masks = {str(s): {t: select(binary, s, t) for t in TIMES} for s in seeds}
    for s in seeds:
        for t in TIMES:
            verify_mask(s, t, masks[str(s)][t])

    def run_one(path, s, d):
        return capture(path, s, materialize(masks[str(s)], d))

    cost = collect(binary, folder, seeds, designs(), jobs, runner=run_one, revision=REVISION)
    print(json.dumps(cost), flush=True)
    data = assemble(
        folder, seeds, designs(), revision=REVISION, checker=runner(masks, check_family)
    )
    return {"masks": masks, "trials": data}


def summarize(data, seeds):
    masks = data["masks"]
    if sorted(masks) != sorted(map(str, seeds)):
        raise ValueError("unmatched calibration starts")
    for s in seeds:
        for t in TIMES:
            verify_mask(s, t, masks[str(s)][t])
    verify(data["trials"], seeds, designs(), revision=REVISION, checker=runner(masks, check_family))
    stats = {s: {} for s in seeds}
    untreated = {}
    for row in data["trials"]:
        desc = row["description"]
        s, d = desc["seed"], desc["spec"]
        t, mode, source, p, first = (
            d[k] for k in ("timing", "mode", "source", "practice", "first")
        )
        spec = materialize(masks[str(s)], d)
        sample = pair_metrics(row | {"description": desc | {"spec": spec}})
        level = mean(
            r["response"]["series"][-1]["intervention"]["magnitude"] for r in row["records"]
        ) / len(spec["intervention"]["contacts"])
        if (p or mode == "fixed") and abs(level - 0.1) > 1e-6:
            raise ValueError("static weight changed")
        if not p:
            responses = [[m["responses"] for m in r["response"]["series"]] for r in row["records"]]
            key = (s, t, mode, first)
            if untreated.setdefault(key, responses) != responses:
                raise ValueError("choice of measurement changed untreated activity")
        for test in (0, 1):
            stats[s][t, mode, source, f"{p}{test}", first] = sample[test] | {"weight": level}
    starts = {}
    for s, rows in stats.items():
        starts[str(s)] = {
            f"{mode}-{source}-{phase}": {
                k: mean(rows[t, mode, source, phase, i][k] for t, i in product(TIMES, (0, 1)))
                for k in FIELDS
            }
            for mode, source, phase in product(MODES, INDICES, STAGES)
        }
    contrasts = {}
    for mode, phase in product(MODES, STAGES):
        a, b = [f"{mode}-{source}-{phase}" for source in INDICES]
        contrasts[f"{mode}-{phase}"] = {
            k: estimate([starts[str(s)][a][k] - starts[str(s)][b][k] for s in seeds])
            for k in FIELDS
        }
    size = [len(masks[str(s)][t]["pairs"]) for s, t in product(seeds, TIMES)]
    return {"starts": starts, "contrasts": contrasts, "matched": [min(size), mean(size), max(size)]}


def main(seeds):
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
        write(args.archive, collect_data(args.binary, args.folder, seeds, args.jobs))
    result = summarize(read(args.archive), seeds)
    write(args.estimates, result)
    print("matches", result["matched"])
    for k, r in result["contrasts"].items():
        print(k, *(round(r[f]["mean"], 4) for f in ("both", "kept", "side", "tie", "weight")))


if __name__ == "__main__":
    main(PILOT)
