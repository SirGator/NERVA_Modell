"""Identify the same behavioral, internal and novel transfer cases in each intervention."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read

from .exchange import PAIRS, TIMES, designs


def compare(x, t=96):
    if t not in TIMES:
        raise ValueError("unobserved time")
    rows = {}
    for key in designs():
        who = key.split("-")[0]
        other = next(k for pair in PAIRS if who in pair for k in pair if k != who)
        row = Counter()
        for start in x["starts"].values():
            target, recipient, donor = (start[k][str(t)] for k in (key, who, other))
            correct = target["correct"]
            internal = target["internal"]
            row.update(
                {
                    "gained": (correct & ~recipient["correct"]).bit_count(),
                    "lost": (recipient["correct"] & ~correct).bit_count(),
                    "motor_only": (correct & ~internal).bit_count(),
                    "internal_only": (internal & ~correct).bit_count(),
                    "both": (correct & internal).bit_count(),
                    **{
                        f"diff_{m}": (target[m] ^ donor[m]).bit_count()
                        for m in ("correct", "internal", "transfer")
                    },
                }
            )
        rows[key] = dict(row)
    return rows


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("estimates", type=Path)
    p.add_argument("--step", type=int, choices=TIMES, default=96)
    a = p.parse_args()
    for name, row in compare(read(a.estimates), a.step).items():
        print(name, row)
