"""Identify the sign from the native retinal field and independently replay all motor decisions."""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.trials import read

from .audit_retinal_field import LETTERS, NAMES, VIEWS
from .audit_selectivity import assess
from .cohort import records


def measurements(rows):
    banks = {k: {} for k in NAMES}
    for row in rows:
        meta = row["description"]
        v, k = VIEWS[meta["seed"]], meta["name"]
        book = banks[k]
        cues = row["records"][0]["response"]["tests"][:9]
        if (v, "-") in book:
            raise ValueError("repeated retinal view")
        book[v, "-"] = 0
        for label, test in zip(LETTERS, cues, strict=True):
            if test["cue"] != sorted(set(test["cue"])) or len(test["cue"]) != 24:
                raise ValueError("incomplete electrode field")
            book[v, label] = sum(2**i for i in test["cue"])
    if any(len(v) != 70 for v in banks.values()):
        raise ValueError("missing field measurement")
    return banks


def audit(rows, x, retina):
    counts = Counter()
    cohort = range(31100, 31135)
    needed = set(product(cohort, NAMES))
    banks = measurements(retina)
    expected = {str(k): "".join(group) for k, group in enumerate(combinations("imcxhry", 4), 31100)}
    if expected != x["assignments"] or set(x["means"]) != set(NAMES):
        raise ValueError("changed rotation")
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        needed.remove((n, k))
        if meta["spec"]["retina"] != k or meta["spec"]["rotation"] != 31100:
            raise ValueError("unexpected treatment")
        rate, hits = assess(row, counts, 31100, signals=banks[k])
        assert_equal(rate, x["starts"][str(n)][k])
        if hits != x["by_sign"][str(n)][k]:
            raise ValueError("incorrect responses on individual signs")
    if needed or set(x["by_sign"]) != set(expected) or set(x["starts"]) != set(expected):
        raise ValueError("incomplete measurements")
    for key, values in x["means"].items():
        assert_equal(
            values, {label: mean(x["starts"][n][key][label] for n in expected) for label in values}
        )
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--retina", type=Path, default=Path(__file__).parent / "results/retinal-field.jsonl.xz"
    )
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina)))
