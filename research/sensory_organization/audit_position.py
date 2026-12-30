"""Independently count complete query reversals in raw motor panels."""

import json
import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path

from .audit_confirmation import fires
from .trials import read


def recount(trials):
    counts = defaultdict(Counter)
    seen = set()
    for trial in trials:
        d = trial["description"]
        name, spec, seed = d["name"], d["spec"], d["seed"]
        if (name, seed) in seen or len(trial["records"]) != 2:
            raise ValueError("unpaired or repeated trials")
        seen.add((name, seed))
        if "rule" in spec:
            continue
        pools = list(range(4))
        random.Random(f"ports/{seed}").shuffle(pools)
        blocks = spec.get("conditions", ["asked"])
        rows = [r["response"]["series"][-1]["responses"] for r in trial["records"]]
        for row in rows:
            if len(row) != 144 * len(blocks) + 1 or fires(row[-1]) is not None:
                raise ValueError("unexpected test panel")
        for t, block in enumerate(blocks):
            for v in range(6):
                for pair, (a, b) in enumerate(((0, 1), (2, 3), (0, 2), (1, 3), (0, 3), (1, 2))):
                    label = "held" if pair // 2 == seed % 3 else "old"
                    view = "seen" if v < 3 else "new"
                    stats = counts[name, f"{block}-{label}-{view}"]
                    right = []
                    for w, row in enumerate(rows):
                        j = 144 * t + 24 * v + 4 * pair
                        # Forward and reverse, each with both questions, in native panel order.
                        x, y = pools[a], pools[b]
                        oracle = [x, y, y, x] if w == 0 else [y, x, x, y]
                        hits = [fires(row[j + pos]) == target for pos, target in enumerate(oracle)]
                        stats["items"] += sum(hits)
                        stats["full"] += all(hits)
                        right.append(hits)
                    stats["reassigned"] += all(map(all, right))
                    stats["n"] += 1
    return counts


def audit(rows, lines):
    found = recount(rows)
    expected = {
        (r["name"], k): m
        for r in lines
        for k, m in r.items()
        if k not in ("name", "n")
        and r["name"] not in ("plain-first", "plain-last", "relay-first", "relay-last")
    }
    if found.keys() != expected.keys():
        raise ValueError("unexpected question panel")
    for key, stats in found.items():
        for measure, n in (("items", 8), ("full", 2), ("reassigned", 1)):
            if abs(stats[measure] / (stats["n"] * n) - expected[key][measure]) > 1e-10:
                raise ValueError((key, measure))
    return {
        "checked": 3 * len(found),
        "question_groups": sum(x["n"] for x in found.values()),
        "held_reassigned": sum(x["reassigned"] for k, x in found.items() if "-held-" in k[1]),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("summary", type=Path)
    args = p.parse_args()
    print(
        audit(
            read(args.archive), [json.loads(line) for line in args.summary.read_text().splitlines()]
        )
    )
