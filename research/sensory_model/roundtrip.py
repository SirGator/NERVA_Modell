"""Identify the same pairs and views at acquisition, after reversal, and after return."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read

from .audit_omission import cases


def count(rows):
    by_seed = {}
    for r in rows:
        meta = r["description"]
        name = meta["name"]
        if name in ("original", "both", "return"):
            entries = by_seed.setdefault(meta["seed"], {})
            if name in entries:
                raise ValueError("duplicate longitudinal condition")
            entries[name] = cases(r, reverse=name == "both")
    for field in ("full", "exact"):
        counts = Counter()
        for d in by_seed.values():
            for a, b, c in zip(*(d[k][field] for k in ("original", "both", "return")), strict=True):
                counts[f"{int(a)}{int(b)}{int(c)}"] += 1
        if sum(counts.values()) != 18 * len(by_seed):
            raise ValueError("unbalanced sign pairs")
        yield field, dict(sorted(counts.items()))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    for name, value in count(read(p.parse_args().archive)):
        print(name, value)
