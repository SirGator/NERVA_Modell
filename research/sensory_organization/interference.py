"""Identify the source of B displacement after A refresh by crossing weight histories."""

import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from statistics import mean

from .relearning import build as history
from .savings import strength
from .savings_confirmation import SEEDS
from .trials import (
    NOVEL,
    WORLDS,
    assemble,
    collect,
    digest,
    read,
    run,
    validate,
    validate_responses,
    verify,
    write,
)

REVISION = "d56b682e9d5e7cac210f85582745336598b3de0e"
LEARNING = ("both", "inner", "motor", "neither")
CROSSES = ("old_inner", "old_motor", "old_both", "release")


def designs():
    return {
        f"{order}-{learn}": {"swap": order, "learning": learn}
        for order, learn in product((0, 1), LEARNING)
    }


def build(seed, world, spec):
    job = history(seed, world, {"history": "ab", "branch": "repeat", "swap": spec["swap"]})
    job.pop("intervention")
    job["at"] = [0, 36, 72, 108, 120]
    job["partition"] = {
        "after": 72,
        "learning": spec["learning"],
        "compare": [108] if spec["learning"] == "both" else [],
    }
    return job


def check_family(seed, spec, records, *, factory=build):
    maps = {}
    for world, record in zip(WORLDS, records, strict=True):
        job = factory(seed, world, spec)
        if record["request"] != digest(job):
            raise ValueError("unmatched history")
        validate(job, record["response"])
        times = {r["step"]: r for r in record["response"]["series"]}
        for t, point in times.items():
            if ("since_split" in point) != (t > 72) or ("cross" in point) != (
                t in job["partition"]["compare"]
            ):
                raise ValueError("wrong intervention time")
            if t <= 72:
                continue
            updates = point["since_split"]
            if len(updates) != 3 or any(
                (j == 1 or spec["learning"] not in (bank, "both"))
                and (v["absolute"] != 0 or v["increased"] or v["decreased"])
                for j, (bank, v) in enumerate(zip(("inner", "eye", "motor"), updates, strict=True))
            ):
                raise ValueError("update on a fixed contact")
            if "cross" in point:
                cross = point["cross"]
                expected = set(CROSSES)
                if job["partition"].get("by_change"):
                    expected.update(("old_increased", "old_decreased"))
                if set(cross) != expected or cross["release"] != point["responses"]:
                    raise ValueError("not a reversible weight substitution")
                for replies in cross.values():
                    validate_responses(job, replies)
        maps[world] = times
    for w in WORLDS:
        if maps[w][0] != maps[0][0] or maps[w][36] != maps[w ^ 2][36]:
            raise ValueError("unlearned associations affected the choices")
    return maps


def capture(binary, seed, spec):
    records = [run(binary, build(seed, world, spec)) for world in WORLDS]
    check_family(seed, spec, records)
    return records


def switches(seed, panel, role, step):
    return {
        (v, i, bg): strength(panel, seed, role, v, i, bg, step) == 2
        for v, i, bg in product(NOVEL, (0, 1), (0, 1))
    }


def score(seed, prefix, panel, t):
    result = {}
    for role in "ab":
        before = switches(seed, prefix, role, 72)
        end = switches(seed, panel, role, t)
        result[role] = mean(end.values())
        result[role + "_kept"] = mean(before[k] and end[k] for k in before)
        result[role + "_gained"] = mean(not before[k] and end[k] for k in before)
        result[role + "_lost"] = mean(before[k] and not end[k] for k in before)
        if role == "a":
            first = switches(seed, prefix, role, 36)
            result["back"] = mean(first[k] and not before[k] and end[k] for k in first)
    result["both"] = (result["a"] + result["b"]) / 2
    return result


def compare(rows):
    panels = {}
    for row in rows:
        d = row["description"]
        conf = d["spec"]
        seed = d["seed"]
        panels[conf["swap"], conf["learning"]] = check_family(seed, conf, row["records"])
    all_scores = []
    exact = 0
    for order in (0, 1):
        parent = panels[order, "both"]
        values = {"baseline": score(seed, parent, parent, 72)}
        for mode in LEARNING:
            panel = panels[order, mode]
            if any(parent[w][i] != panel[w][i] for w, i in product(WORLDS, (0, 36, 72))):
                raise ValueError("unequal histories at the split")
            values[mode] = score(seed, parent, panel, 108)
            values[mode + "_follow"] = score(seed, parent, panel, 120)
        for tag in CROSSES:
            fork = {w: {108: {"responses": parent[w][108]["cross"][tag]}} for w in WORLDS}
            values[tag] = score(seed, parent, fork, 108)
            if tag == "old_both":
                exact += sum(
                    fork[w][108]["responses"] == parent[w][72]["responses"] for w in WORLDS
                )
        all_scores.append(values)
    return {
        k: {f: mean(row[k][f] for row in all_scores) for f in v} for k, v in all_scores[0].items()
    }, exact


def analyze(rows, seeds=SEEDS):
    plans = designs()
    verify(rows, seeds, plans, revision=REVISION, checker=check_family)
    starts = {}
    matched = 0
    for j, s in enumerate(seeds):
        scores, n = compare(rows[j * len(plans) : (j + 1) * len(plans)])
        matched += n
        starts[str(s)] = scores
    return {"starts": starts, "restored_questions": matched, "panels": 8 * len(seeds)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    p.add_argument("--estimates", required=True, type=Path)
    a = p.parse_args()
    if bool(a.binary) != bool(a.folder):
        p.error("specify both folder and binary")
    if a.binary:
        print(
            json.dumps(
                collect(
                    a.binary, a.folder, SEEDS, designs(), a.jobs, revision=REVISION, runner=capture
                )
            ),
            flush=True,
        )
        write(
            a.archive, assemble(a.folder, SEEDS, designs(), revision=REVISION, checker=check_family)
        )
    estimates = analyze(read(a.archive))
    write(a.estimates, estimates)
    print("restored", estimates["restored_questions"], "of", estimates["panels"])
