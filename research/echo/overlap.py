"""Diagnostic overlap of pixel patterns. This module cannot act in a VM."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from observatory import journal
from .audit import audit, require
from .run import BINARY, KEYS


def overlaps(rows):
    patterns = {}
    counts = Counter()
    gaps = defaultdict(list)
    for r in rows:
        active = frozenset(r["net"]["active"])
        if r["phase"] == "practice":
            old = patterns.setdefault(r["sent"], active)
            require(active == old, "more than one training pattern per key")
        else:
            require(set(patterns) == set(KEYS), "missing training effect")
            hit = len(active & patterns[r["expected"]])
            rival = max(len(active & val) for k, val in patterns.items() if k != r["expected"])
            gaps[r["phase"]].append([hit, rival])
    for pattern in patterns.values():
        counts.update(pattern)
    return dict(shared=sum(n == len(patterns) for n in counts.values()),
                no_private=sum(all(counts[i] > 1 for i in p) for p in patterns.values()),
                support=len(counts), matches=gaps)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    for path in args.folders:
        report = audit(path, args.binary.resolve(), arms=["plastic"], settings={"depression": 0.0004})
        report["overlap"] = overlaps(journal.entries(path))
        print(journal.compact(report), flush=True)
