"""Rebuild both orderings and count newly gained and lost cases at each original index."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read

from .audit_question_layout import ROOT
from .audit_question_layout import audit as inspect
from .audit_question_rates import masks
from .cohort import records

SEEDS = range(31340, 31364)
NAMES = ("low", "uniform", "unchanged", "reverse", "high")


def verify(x):
    totals = {k: Counter() for k in x["means"]}
    totals.update({k: Counter() for k in NAMES})
    differences = {}
    for n, data in x["starts"].items():
        diff = 0
        for arm, result in data.items():
            name = arm.split("-")[0]
            checkpoints = result["masks"]
            if set(checkpoints) != {"96", "192", "288"}:
                raise ValueError("unexpected challenge time")
            initial = checkpoints["96"]["first"]
            for sample in checkpoints.values():
                for v in sample.values():
                    for field, value in v.items():
                        limit = 9 if "transfer" in field else 18
                        if type(value) is not int or not 0 <= value < 2**limit:
                            raise ValueError("invalid case index")
            counts = Counter()
            for j in range(18):
                bit = 1 << j
                learned = bool(initial["correct"] & bit)
                counts["initial"] += learned
                successes = []
                for i, label in enumerate(["early", "late"], 2):
                    pair = checkpoints[str(96 * i)]
                    a = bool(pair["first"]["correct"] & bit)
                    b = bool(pair["second"]["correct"] & bit)
                    successes.append(learned and a and b)
                    counts[label + "_a"] += a
                    counts[label + "_b"] += b
                    for key in ["correct", "internal", "transfer"]:
                        counts[label + "_" + key] += all(
                            x[key] & bit for x in [initial, pair["first"], pair["second"]]
                        )
                before, after = successes
                counts["gained"] += after and not before
                counts["lost"] += before and not after
                diff += before * {"low": 1, "uniform": -1}.get(name, 0)
            totals[arm].update(counts)
            totals[name].update(counts)
        differences[n] = diff
    if differences != x["difference"] or {k: dict(v) for k, v in totals.items()} != x["totals"]:
        raise ValueError("different paired gains or losses")


def audit(rows, x, retina, glyphs):
    selected = {k: masks()[k] for k in NAMES}
    stats = inspect(rows, x, retina, glyphs, conditions=selected, seeds=SEEDS)
    verify(x)
    return stats


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--retina", type=Path, default=ROOT / "retinal-field.jsonl.xz")
    p.add_argument("--glyphs", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina), records(a.glyphs)))
