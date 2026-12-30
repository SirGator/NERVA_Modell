"""Recover the set of eligible cases and recompute matched areas and paired evidence."""

from argparse import ArgumentParser
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_reacquisition import HISTORIES
from .audit_reacquisition import audit as validate


def outcomes(measurements, case):
    return [int(bool(measurements[str(i)]["correct"] & (1 << case))) for i in range(0, 193, 24)]


def paired(result):
    rng = np.random.default_rng(20261230)
    samples = rng.integers(24, size=(99999, 24))
    for k, b in (("rule", "opposite"), ("motor", "alternate")):
        values = []
        measured = []
        count = 0
        for n, r in result["starts"].items():
            rule, control, fresh, recent = (r[h]["masks"] for h in (k, b, "fresh", k + "_only"))
            accepted = []
            for j in range(18):
                if not (rule["-192"]["correct"] & (1 << j)):
                    continue
                if any(z["0"]["correct"] & (1 << j) for z in (rule, control, fresh, recent)):
                    continue
                if all(z["0"][b] & (1 << j) for z in (rule, control, recent)):
                    accepted.append(j)
            known = result["matched"][n][k]
            if not accepted:
                if known != {
                    "eligible": 0,
                    "experienced": None,
                    "opposing": None,
                    "fresh": None,
                    "same_dose": None,
                }:
                    raise ValueError("imputed an unobserved curve")
                values.append(np.zeros(4))
                continue
            series = np.array(
                [[outcomes(w, j) for j in accepted] for w in (rule, control, fresh, recent)]
            )
            score = (series[:, :, 1:] + series[:, :, :-1]).mean(axis=(1, 2)) / 2
            mask = sum(2**j for j in accepted)
            if known["eligible"] != mask or not np.allclose(
                score,
                [known[f] for f in ("experienced", "opposing", "fresh", "same_dose")],
                rtol=0,
                atol=1.0e-12,
            ):
                raise ValueError("incorrectly matched trials")
            values.append(score)
            measured.append(score)
            count += len(accepted)
        a = np.array(values)
        for column, ref in enumerate(("opposing", "fresh", "same_dose"), 1):
            gain = a[:, 0] - a[:, column]
            high = int((gain > 0.020000000001).sum())
            p = sum(comb(24, j) for j in range(25 - high)) / 2**24
            lo, hi = np.quantile(gain[samples].mean(axis=1), [1 / 240, 239 / 240])
            v = result["comparisons"][f"{k}-{ref}"]
            if measured:
                observed = np.asarray(measured)
                if not np.allclose(
                    observed.mean(axis=0)[[0, column]],
                    [v["experienced"], v["control"]],
                    rtol=0,
                    atol=1.0e-10,
                ):
                    raise ValueError("incorrect conditional area")
            elif any(v[name] is not None for name in ("experienced", "control")):
                raise ValueError("missing observations")
            if (
                v["n"] != 24
                or v["observed"] != len(measured)
                or v["eligible"] != count
                or v["above_margin"] != high
                or v["tail"] != p
                or v["positive"] != int((gain > 1e-10).sum())
                or v["negative"] != int((gain < -1e-10).sum())
                or not np.allclose(
                    [lo, hi, gain.mean()],
                    [*v["interval"], v["mean"]],
                    rtol=0,
                    atol=1.0e-10,
                )
            ):
                raise ValueError("unmatched area comparison")


def audit(rows, x):
    totals = validate(
        rows, x, range(30780, 30804), HISTORIES | {"rule_only": "NNNN", "motor_only": "MMMM"}
    )
    paired(x)
    return totals


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
