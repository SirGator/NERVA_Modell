"""Audit the diagnostic threshold shift and measure unreleased evidence for bold k."""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path
from statistics import mean

import numpy as np

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.trials import read, targets

from .audit_glyph_roles import INDEX, PANELS, banks
from .audit_retinal_calibrated import verify
from .audit_selectivity import assess
from .cohort import records
from .retinal_thresholds import stimulus


def evidence(n, active, row):
    index = list(active).index("c")
    port = targets(n, 0)[index]
    out = []
    for w, t in enumerate(row["records"]):
        take = np.array(
            [
                v == "bold" and pair[q ^ w] == "c"
                for v, pair, q in product(
                    ("zoom2", "joint", "bold"), permutations(INDEX + "-", 2), (0, 1)
                )
            ]
        )
        charge = stimulus(t["response"])[take, :, 0]
        if len(charge) != 14:
            raise ValueError("unbalanced letter probes")
        correct = charge[:, port]
        competitor = np.delete(charge, port, 1).max(axis=1)
        out.extend(zip(correct.tolist(), competitor.tolist(), strict=True))
    return out


def audit(rows, x, retina, baseline):
    signals = banks(retina)
    previous = (r for r in baseline if r["description"]["name"] == "paired")
    counts = Counter()
    recordings = verify(
        rows, previous, counts, thresholds={"lower": (0.220, 0.365)}, previous_name="paired"
    )
    assignments = {
        i + n: (i, k, "".join(s))
        for i, k in PANELS.items()
        for n, s in enumerate(combinations(INDEX, 4))
    }
    charges = []
    for n, row in zip(assignments, recordings, strict=True):
        first, k, assigned = assignments[n]
        r = x["groups"][k]
        d = row["description"]
        spec = d["spec"]
        if (d["name"], d["seed"], spec["retina"], spec["program"]) != ("lower", n, "paired", "SS"):
            raise ValueError("wrong order or layout")
        if r["assignments"][str(n)] != assigned:
            raise ValueError("changed group")
        rates, hits = assess(row, counts, first, signals=signals[k, "paired"], ordered=True)
        assert_equal(rates, r["starts"][str(n)]["lower"])
        if hits != r["by_sign"][str(n)]["lower"]:
            raise ValueError("different per-letter result")
        if first == 31200 and "c" in assigned:
            charges.extend(evidence(n, assigned, row))
    if counts["different"] or counts["trials"] != 47040:
        raise ValueError("motor prediction disagrees with the native result")
    for first, k in PANELS.items():
        r = x["groups"][k]
        for name, metrics in r["means"].items():
            if name != "lower":
                raise ValueError("unexpected treatment")
            assert_equal(
                metrics,
                {
                    field: mean(
                        r["starts"][str(i)]["lower"][field] for i in range(first, first + 35)
                    )
                    for field in metrics
                },
            )
        assert_equal(r["means"]["lower"], x["means"][k])
    if len(charges) != 560:
        raise ValueError("incomplete diagnostic")
    return dict(counts) | {
        "correct_min": min(a for a, b in charges),
        "correct_max": max(a for a, b in charges),
        "rival_max": max(b for a, b in charges),
        "correct_strongest": sum(a > b for a, b in charges),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    source = Path(__file__).parent / "results"
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--retina", type=Path, default=source / "glyph-field.jsonl.xz")
    p.add_argument("--baseline", type=Path, default=source / "glyph-roles.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina), records(a.baseline)))
