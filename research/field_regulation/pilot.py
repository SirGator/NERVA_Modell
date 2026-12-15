"""Deterministic activity-only calibration and historical digest checks."""

import shutil
from itertools import product

from fixed_vision import study as old
from fixed_vision.analysis import activity, require
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import ARCHIVE, STAGES, get, parser, rows, stage


def anchors(folder, output, workers):
    jobs = [
        dict(**s, series="anchor")
        for s in old.design(True)
        if s["seed"] == 79011
        and s["family"] == 81
        and s["dose"] == 2
        and s["arm"] in ("both", "frozen")
    ]
    archive = {a["id"]: a for a in rows(ARCHIVE)}
    require(len(jobs) == 8, "anchors")
    stage(folder, jobs, workers, [])
    checks = []
    for s in jobs:
        r = get(folder, s)[0]
        ref = archive[s["id"]]
        for key in ("request_sha", "output_sha"):
            require(r[key] == ref[key], "historical mismatch")
        checks.append(
            dict(id=s["id"], request=r["request_sha"], output=r["output_sha"], **r["cost"])
        )
    write(output / "anchors.csv", checks)
    shutil.copyfile(folder / "manifest.json.gz", output / "anchors.json.gz")


def metrics(item):
    responses = {}
    for (p, v, k), event in zip(item["tags"], item["result"]["rows"], strict=True):
        if p in STAGES[1:] and v:
            responses[p, v, k] = activity(event)
    good = sum(
        all(
            0 < responses[p, v, k][i]["active"] < 58
            for p, v, i in product(STAGES[1:], ("shift", "two"), (0, 3))
        )
        for k in (0, 1)
    )
    result = {"good": good}
    for v, (layer, i) in product(("shift", "two"), (("S", 0), ("C", 3))):
        values = [responses[p, v, k][i] for p, k in product(STAGES[1:], (0, 1))]
        for key in ("silent", "saturated", "active"):
            result[f"{layer}_{v}_{key}"] = sum(r[key] for r in values)
    return result


def pilot(folder, output, workers, fields):
    jobs = []
    for i, (field, arm) in enumerate(fields):
        for seed, f in product(range(84001, 84005), (81, 82)):
            jobs.append(
                {
                    "id": f"{i}-{seed}-{f}",
                    "seed": seed,
                    "family": f,
                    "field": field,
                    "arm": arm,
                    "dose": 2,
                    "series": "pilot",
                    "layout": "feedback",
                    "index": i,
                }
            )
    stage(folder, jobs, workers, [])
    records = []
    for s in jobs:
        r = get(folder, s)[0]
        records.append(
            dict(
                id=s["id"],
                index=s["index"],
                seed=s["seed"],
                family=s["family"],
                request=r["request_sha"],
                output=r["output_sha"],
                **metrics(r),
                **r["cost"],
            )
        )
    write(output / (folder.name + ".csv"), records)
    shutil.copyfile(folder / "manifest.json.gz", output / (folder.name + ".json.gz"))
    table = []
    for i, (field, arm) in enumerate(fields):
        subset = [r for r in records if r["index"] == i]
        totals = {k: sum(r[k] for r in subset) for k in records[0] if k.startswith(("S_", "C_"))}
        vector = {k: v / (48 * 64 if k.endswith("_active") else 48) for k, v in totals.items()}
        penalty = sum(
            totals[k]
            for k in ("S_two_saturated", "C_shift_silent", "C_two_saturated", "S_shift_silent")
        )
        table.append(
            dict(
                **field,
                arm=arm,
                good=sum(r["good"] for r in subset),
                penalty=penalty,
                activity=vector,
            )
        )
    return table


def distance(target, candidate):
    delta = [abs(v - candidate["activity"][k]) for k, v in target["activity"].items()]
    return max(delta), sum(delta), candidate["offset"]


def calibrate(root, output, workers):
    output.mkdir(parents=True)
    anchors(root / "anchors", output, workers)
    fields = [
        ({"nested": True, "gain": a, "lower": b, "offset": 0.0, "slow": False}, "varied")
        for a, b in product((0.04, 0.1, 0.2), (0.16, 0.28, 0.40))
    ]
    trial = pilot(root / "rates", output, workers, fields)
    selected = min(trial, key=lambda x: (-x["good"], x["penalty"], x["gain"], x["lower"]))
    b = selected["lower"]
    a = selected["gain"]
    fields = [({"nested": True, "gain": a, "lower": b, "offset": 0.0, "slow": True}, "varied")]
    fields += [
        ({"nested": True, "gain": 0.0, "lower": b, "offset": d, "slow": slow}, "frozen")
        for slow, d in product((False, True), (0.0, 0.125, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0))
    ]
    controls = pilot(root / "static", output, workers, fields)
    matches = []
    for slow, target in enumerate((selected, controls[0])):
        matches.append(min(distance(target, x) for x in controls[1:] if x["slow"] == bool(slow)))
    choice = {"gain": a, "lower": b, "offsets": [r[-1] for r in matches]}
    lab.save(
        output / "calibration.json",
        {"rates": trial, "static": controls, "matched": matches, "choice": choice},
    )
    print("Selected", choice, "match", matches)


if __name__ == "__main__":
    args = parser()
    calibrate(args.folder, args.output, args.workers)
