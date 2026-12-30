"""Recheck both transplant directions and the five paired comparisons."""

from argparse import ArgumentParser
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_exchange import audit as validate
from .cohort import records


def paired(x):
    labels = {"gate", "prediction", "both", "motor", "prediction-gate"}
    if set(x["comparisons"]) != labels:
        raise ValueError("unexpected contrast")
    positive = []
    for n in range(31010, 31034):
        complete = {k: z["96"]["correct"].bit_count() for k, z in x["starts"][str(n)].items()}

        def margin(direction, swap="", complete=complete):
            return complete[direction[0] + swap] - complete[direction[1] + swap]

        choice = ("rule", "opposite")
        motor = ("motor", "alternate")
        d = {k: margin(choice) - margin(choice, "-" + k) for k in ("both", "gate", "prediction")}
        d["motor"] = margin(motor) - margin(motor, "-motor")
        d["prediction-gate"] = margin(choice, "-gate") - margin(choice, "-prediction")
        positive.append(d)
    sample = np.random.default_rng(20261230).integers(24, size=(99999, 24))
    for label in labels:
        changes = np.asarray([s[label] for s in positive])
        lo, hi = np.quantile(changes[sample].mean(axis=1) / 36, [0.005, 0.995])
        wins = int((changes >= 2).sum())
        p = sum(comb(24, j) for j in range(25 - wins)) / 2**24
        r = x["comparisons"][label]
        if (
            r["n"] != 24
            or wins != r["above_margin"]
            or r["tail"] != p
            or int((changes > 0).sum()) != r["positive"]
            or int((changes < 0).sum()) != r["negative"]
            or not np.allclose(
                [changes.mean() / 36, lo, hi, 0.99],
                [r["mean"], *r["interval"], r["coverage"]],
                atol=1e-11,
                rtol=0,
            )
        ):
            raise ValueError(("different joint contrast", label))


def audit(rows, x):
    counts = validate(rows, x, range(31010, 31034))
    paired(x)
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
