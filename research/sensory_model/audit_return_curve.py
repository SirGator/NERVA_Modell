"""Independently replay each fork from initialization and match the earlier long histories."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.audit_temporal import panel
from sensory_organization.trials import read

from .audit_reacquisition import score
from .budget_replay import verify_series
from .cohort import batches, records

PAIRS = {"rule": "opposite", "motor": "alternate"}
COUNTER = [96, 192, 288, 384, 480, 576, 768, 1152, 1344]
STEPS = (0, 72, 84, 96, 108, 120)
HEAD = ("seed", "timed_visual", "cells", "contacts")


def replay(branches, original, count):
    previous = 0
    tests = {}
    if len(branches) != len(COUNTER):
        raise ValueError("unexpected number of branches")
    archived = {t["step"]: t for t in original["trajectory"]}
    for c, entry in zip(COUNTER, branches, strict=True):
        base, after = entry["prior"], entry["branch"]
        step = c + 96
        if entry["count"] != c or any(not base[k] == original[k] == after[k] for k in HEAD):
            raise ValueError("different continuation")
        for record in (base, after):
            if "retrieval" in record or "exchange" in record:
                raise ValueError("unapproved replacement or retrieval")
        for k in ("training", "boundaries"):
            if base[k] != original[k][previous:step]:
                raise ValueError("continuation diverged from long practice")
        if after["training"] != original["training"][4704:4824]:
            # Compare input and teaching events only. Responses and changes
            # depend on the weight state at this particular return.
            for a, b in zip(after["training"], original["training"][4704:4824], strict=True):

                def presented(t):
                    return [(j, hexes) for j, hexes in t["events"] if j in (1, 2401, 3601, 6201)]

                if presented(a) != presented(b):
                    raise ValueError("new return example or different ordering")
        if [b["step"] for b in after["boundaries"]] != list(range(step + 1, step + 121)):
            raise ValueError("incorrect learning clock")
        initial = {"step": step, "tests": base["tests"], "weights": base["weights"]}
        if step in archived:
            if initial != archived[step]:
                raise ValueError("different initial panel from the long history")
            count["archived"] += 1
        if [q["step"] - step for q in after["trajectory"]] != list(STEPS[1:-1]):
            raise ValueError("missing return test")
        full = after | {
            "trajectory": [initial, *after["trajectory"]],
            "training": original["training"][:step] + after["training"],
            "boundaries": original["boundaries"][:step] + after["boundaries"],
        }
        count.update(verify_series(full))
        for t, r in zip(STEPS, [*full["trajectory"], full], strict=True):
            if len(r["tests"]) != 157:
                raise ValueError("incomplete test panel")
            tests[c, t] = r["tests"]
        previous = step
    return tests


def compare(rows, archive, count, n):
    tasks = list(panel(n, True))
    measurements = {}
    for key in (*PAIRS, *PAIRS.values()):
        readings = []
        for branches, old in zip(rows[key], archive[key], strict=True):
            if old["response"]["seed"] != n:
                raise ValueError("unmatched control seed")
            readings.append(replay(branches, old["response"], count))
        if len(readings) != 2:
            raise ValueError("a meaning is missing")
        measurements[key] = readings
    scores = {}
    for key, data in measurements.items():
        scores[key] = {
            str(c): {str(t): score(n, tasks, [{"tests": r[c, t]} for r in data]) for t in STEPS}
            for c in COUNTER
        }
    diffs = {}
    for a, b in PAIRS.items():
        gaps = {}
        for c in COUNTER:
            gaps[str(c)] = {}
            for t in STEPS:
                gaps[str(c)][str(t)] = [
                    sum(x["events"] != y["events"] for x, y in zip(i[c, t], j[c, t], strict=True))
                    for i, j in zip(measurements[a], measurements[b], strict=True)
                ]
        diffs[a] = gaps
    return {"scores": scores, "different": diffs}


def audit(rows, x, long, starts=range(31050, 31062)):
    counts = Counter()

    def arms(items):
        if len(items) != 4:
            raise ValueError("missing learning history")
        return {r["description"]["name"]: r["records"] for r in items}

    for seed, (n, block), (orig, prior) in zip(starts, batches(rows), batches(long), strict=True):
        if n != seed or orig != n:
            raise ValueError("changed start")
        if compare(arms(block), arms(prior), counts, n) != x["starts"][str(n)]:
            raise ValueError("different individual masks")
    if set(x["starts"]) != set(map(str, starts)):
        raise ValueError("different cohort")
    for a, b in PAIRS.items():
        for c in map(str, COUNTER):
            for t in map(str, STEPS):
                total = Counter()
                for r in x["starts"].values():
                    before = r["scores"][a][c][t]["correct"]
                    control = r["scores"][b][c][t]["correct"]
                    u, v = before.bit_count(), control.bit_count()
                    z = r["different"][a][c][t]
                    total.update(
                        {
                            "previous": u,
                            "control": v,
                            "positive": int(u > v),
                            "negative": int(v > u),
                            "gained": u - (before & control).bit_count(),
                            "lost": v - (before & control).bit_count(),
                            "different_trials": sum(z),
                            "different_pairs": 2 - z.count(0),
                        }
                    )
                if dict(total) != x["means"][a][c][t]:
                    raise ValueError("wrong aggregate")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--control",
        type=Path,
        default=Path(__file__).parent / "results/visual-persistence.jsonl.xz",
    )
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.control)))
