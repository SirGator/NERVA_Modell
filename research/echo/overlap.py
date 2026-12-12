"""Diagnostic overlap of pixel patterns. This module cannot act in a VM."""
import argparse
from collections import Counter, defaultdict
from itertools import chain
import json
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
            if r["sent"] is None:
                require(not active, "change during motor rest")
                continue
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


def transfer(parent, folder):
    """Post-audit diagnostic. Use the actual prior practice, never the parent's test."""
    meta = json.loads((folder / "meta.json").read_text())
    require(meta.get("transfer") and meta.get("completed") and
            meta["parent_journal"] == journal.fingerprint(parent / "journal.jsonl") and
            meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder / "journal.jsonl"),
            "expected matching E2b practice and E3 probes")
    history = (r for r in journal.entries(parent) if r["phase"] == "practice")
    rows = list(journal.entries(folder))
    result = overlaps(chain(history, rows))
    result["seed"] = meta["seed"]
    result["phases"] = {}
    for phase, pairs in result["matches"].items():
        patterns = [r["net"]["active"] for r in rows if r["phase"] == phase]
        result["phases"][phase] = dict(
            distinct=len(set(map(tuple, patterns))), cells=list(map(len, patterns)),
            min_target=min(a for a, _ in pairs), max_target=max(a for a, _ in pairs),
            wins=sum(a > b for a, b in pairs), ties=sum(a == b for a, b in pairs))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--parent", type=Path, help="E2b archive for previously audited E3 probes")
    args = parser.parse_args()
    for path in args.folders:
        if args.parent:
            report = transfer(args.parent, path)
        else:
            report = audit(path, args.binary.resolve(), arms=["plastic"], settings={"depression": 0.0004})
            report["overlap"] = overlaps(journal.entries(path))
        print(journal.compact(report), flush=True)
