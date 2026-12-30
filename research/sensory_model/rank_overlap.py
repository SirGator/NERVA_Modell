"""Identify the same pretraining successes before comparing joint performance at retrieval."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read


def paired(starts, labels=("uniform", "low")):
    totals = Counter()
    for data in starts.values():
        for order in ["original", "flip"]:
            row = {k: data[k + "-" + order]["masks"] for k in labels}
            old = {k: r["96"]["first"]["correct"] for k, r in row.items()}
            common = old[labels[0]] & old[labels[1]]
            totals["common"] += common.bit_count()
            for k, r in row.items():
                for step in (192, 288):
                    a, b = [v["correct"] for v in (r[str(step)]["first"], r[str(step)]["second"])]
                    prefix = f"{k}_{step - 96}_"
                    totals[prefix + "a"] += (common & a).bit_count()
                    totals[prefix + "joint"] += (common & a & b).bit_count()
                    totals[prefix + "other"] += (old[k] & ~common & a & b).bit_count()
                    totals[prefix + "current"] += (a & b).bit_count()
    return dict(totals)


def verify(summary):
    counts = paired(summary["starts"])
    for arm in ("uniform", "low"):
        for t, key in ((96, "early"), (192, "late")):
            prefix = f"{arm}_{t}_"
            joint = counts[prefix + "joint"] + counts[prefix + "other"]
            if joint != summary["totals"][arm][key + "_correct"]:
                raise ValueError("the two starting groups do not partition the joint successes")
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("estimates", type=Path)
    print(verify(read(p.parse_args().estimates)))
