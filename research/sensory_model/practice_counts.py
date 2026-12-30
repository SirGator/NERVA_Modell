"""Reproduce the selection activity by practice block directly from the native events."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read

from .audit_reversal import activity as recount
from .reversal import activity


def counts(rows):
    results = {}
    for row in rows:
        meta = row["description"]
        values = activity(row["records"])
        if values != recount([r["response"] for r in row["records"]]):
            raise ValueError("unmatched gate observations")
        k = meta["name"]
        totals = results.setdefault(k, [Counter() for _ in values])
        for total, stat in zip(totals, values, strict=True):
            total.update(stat)
    return results


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("conditions", nargs="*")
    a = p.parse_args()
    t = counts(read(a.archive))
    print("condition block taught unpaired other off_time")
    for k in a.conditions or t:
        for i, v in enumerate(t[k], 1):
            print(k, i, *[v[x] for x in ("taught", "unpaired", "other", "off_time")])
