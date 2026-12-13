"""Second experiment with matched nominal factors and fresh sequences."""
import argparse
from pathlib import Path
import numpy as np

from . import experiment as e, score

SEEDS = range(6311, 6343)
ROUTES = ("quarter", "fast_pairs", "slow_pairs")
RATES = ROUTES + tuple(rate + "_protected" for rate in ROUTES)
INPUTS = ("coincidence",)


def report(raw, out):
    tables, summary = score.collect(raw, SEEDS, INPUTS, RATES)
    values = {k:np.asarray([row["primary"] for row in tables["coincidence."+k]]) for k in RATES}
    differences = dict(fast_minus_uniform=values["fast_pairs"]-values["quarter"],
                       fast_minus_slow=values["fast_pairs"]-values["slow_pairs"])
    for k in ROUTES:
        differences[k+"_protection"] = values[k+"_protected"]-values[k]
    differences["interaction"] = differences["fast_pairs_protection"]-differences["quarter_protection"]
    comparisons = {k:score.paired_effect(v,6343) for k,v in differences.items()}
    e.save(out/"seeds.json", tables)
    e.save(out/"report.json", dict(groups=e.GROUPS, times=e.TIMES,
                                  comparisons=comparisons, summary=summary))
    print(comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if not set(SEEDS).isdisjoint(e.SEEDS):
        raise ValueError("the follow-up must use fresh observations")
    e.run(args.binary, args.raw, SEEDS, INPUTS, RATES)
    report(args.raw, args.out)
