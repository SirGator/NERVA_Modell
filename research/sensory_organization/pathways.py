"""Identify the contribution of weight changes on four classes of regional connections."""

import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from statistics import mean

from .matching import TIMES, fast, select, verify_mask
from .regional_survey import combination
from .timing import FIELDS, pair_metrics
from .trials import assemble, collect, read, verify, write

REVISION = "43718e35409ddaad0cd8f257bec5bc9c8a6a5a99"
PILOT = list(range(29088, 29094))
TYPES = ("ee", "el", "le", "ll")
MATCHED = ("early", "late")
ALL = (*TYPES, "all", *MATCHED)
METRICS = (*FIELDS, "magnitude")


def paths(value, timing):
    def kind(s):
        return "e" if fast(s, timing) else "l"

    groups = {k: [] for k in TYPES}
    for t, row in enumerate(value["local"], 240):
        for j, s in enumerate(row):
            groups[kind(s) + kind(t)].append(12 * t + j)
    if len(groups["el"]) != len(groups["le"]) or not all(groups.values()):
        raise ValueError("unbalanced crossover")
    groups["all"] = sorted(i for group in groups.values() for i in group)
    for j, k in enumerate(MATCHED):
        groups[k] = sorted(r[j] for r in value["pairs"])
    if not (set(groups["early"]) <= set(groups["el"]) and set(groups["late"]) <= set(groups["ll"])):
        raise ValueError("wrong pairing classes")
    return groups


def designs(mask, groups):
    arms = {}
    left, right = [paths(mask[t], t) for t in TIMES]
    if (
        left["el"] != right["le"]
        or left["le"] != right["el"]
        or mask[TIMES[0]]["local"] != mask[TIMES[1]]["local"]
    ):
        raise ValueError("the two orientations do not exchange the exact same edges")
    for t in TIMES:
        links = paths(mask[t], t)
        for group, practice, first in product(groups, (0, 1), (0, 1)):
            arms[f"{t}-{group}-{practice}-{first}"] = combination(timing=t) | {
                "first": first,
                "intervention": {
                    "contacts": links[group],
                    "practice": bool(practice),
                    "baseline": True,
                    "at": [36, 72],
                },
            }
    return arms


def acquire(binary, folder, seeds, groups, jobs):
    result = []
    costs = []
    for seed in seeds:
        mask = {t: select(binary, seed, t) for t in TIMES}
        variants = designs(mask, groups)
        costs.append(collect(binary, folder, [seed], variants, jobs, revision=REVISION))
        rows = assemble(folder, [seed], variants, revision=REVISION)
        result.append({"seed": seed, "mask": mask, "trials": rows})
    if len({r["engine"] for r in costs}) != 1:
        raise ValueError("different binary")
    print(
        json.dumps({k: sum(r[k] for r in costs) for k in ("complete", "executed", "cpu", "wall")}),
        flush=True,
    )
    return result


def summarize(data, seeds, groups):
    result = {}
    engines = set()
    for block, s in zip(data, seeds, strict=True):
        if block["seed"] != s:
            raise ValueError("unknown seed")
        mask = block["mask"]
        for t in TIMES:
            verify_mask(s, t, mask[t])
        arms = designs(mask, groups)
        verify(block["trials"], [s], arms, revision=REVISION)
        stats = {}
        reference = {}
        for row in block["trials"]:
            d = row["description"]
            engines.add(d["engine"])
            name = d["name"]
            t, k, practice, first = name.split("-")
            raw, acute = pair_metrics(row).values()
            n = len(d["spec"]["intervention"]["contacts"])
            weight = (
                mean(
                    r["response"]["series"][-1]["intervention"]["magnitude"] for r in row["records"]
                )
                / n
            )
            trials = [[m["responses"] for m in rec["response"]["series"]] for rec in row["records"]]
            if practice == "0":
                if reference.setdefault((t, first), trials) != trials:
                    raise ValueError("a retrieval-only intervention affected the learning run")
                stats[t, k, "free", first] = raw | {"magnitude": weight}
                stats[t, k, "acute", first] = acute | {"magnitude": weight}
            else:
                if (
                    raw != acute
                    or abs(weight - 0.1) > 1e-6
                    or trials[0][0] != reference[t, first][0][0]
                ):
                    raise ValueError("incorrect weight lock or changed baseline")
                stats[t, k, "held", first] = raw | {"magnitude": weight}
        result[str(s)] = {
            f"{k}-{phase}": {
                f: mean(stats[t, k, phase, first][f] for t, first in product(TIMES, ("0", "1")))
                for f in METRICS
            }
            for k, phase in product(groups, ("free", "acute", "held"))
        }
    if len(engines) != 1:
        raise ValueError("mismatched engines")
    return result


def series(seeds, groups, analyze):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    p.add_argument("--estimates", required=True, type=Path)
    arg = p.parse_args()
    if bool(arg.binary) != bool(arg.folder):
        p.error("specify both folder and binary")
    if arg.binary:
        write(arg.archive, acquire(arg.binary, arg.folder, seeds, groups, arg.jobs))
    result = summarize(read(arg.archive), seeds, groups)
    write(arg.estimates, analyze(result))
    for k in next(iter(result.values())):
        print(
            k,
            *(
                round(mean(row[k][f] for row in result.values()), 4)
                for f in ("both", "kept", "new", "tie", "side", "magnitude")
            ),
        )


if __name__ == "__main__":
    series(PILOT, ALL, lambda starts: {"starts": starts})
