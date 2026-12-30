"""Audit directed reachability in the 288 regular VGA sessions, without starting a guest."""

import json
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import median

from sensory_organization.trials import read, write

from . import audit_visual_growth as growth
from .cohort import batches, records
from .visual_growth import ARCHIVE

ESTIMATES = ARCHIVE.with_name("region-paths.json.gz")
PAIRS = (
    ("native", "fixed_native"),
    ("h4_clusters", "fixed_h4_clusters"),
    ("h4", "h1"),
    ("h4_layers", "h4"),
    ("h4_clusters", "h4"),
    ("h16", "h4"),
)


def closure(rows):
    """Integer bitsets for positive lengths 1..4 and Warshall's full transitive closure."""
    short = list(rows)
    for _ in range(3):
        longer = short.copy()
        for i, neighbors in enumerate(rows):
            while neighbors:
                bit = neighbors & -neighbors
                longer[i] |= short[bit.bit_length() - 1]
                neighbors -= bit
        short = longer
    reach = list(rows)
    for k in range(len(rows)):
        bit = 1 << k
        targets = reach[k]
        if targets:
            for i, seen in enumerate(reach):
                if seen & bit:
                    reach[i] = seen | targets
    return short, reach


def analyze(parts, arcs, bridges):
    """All active contacts, including inhibitory ones. Isolated cells count as singleton SCCs."""
    cells = [c for part in parts for c in part]
    if not parts or not all(parts) or len(set(cells)) != len(cells):
        raise ValueError("invalid partition")
    rank = {c: i for i, c in enumerate(cells)}
    owner = [i for i, part in enumerate(parts) for _ in part]
    masks = [sum(1 << rank[c] for c in part) for part in parts]
    n = len(cells)
    rows = [0] * n
    incoming = 0
    slots = [Counter() for _ in cells]
    bypass = 0
    for u, v in arcs:
        if u not in rank or v not in rank or u == v:
            raise ValueError("unknown vertex or self-loop")
        a, b = rank[u], rank[v]
        rows[a] |= 1 << b
        incoming |= 1 << b
        target = (owner[b] - owner[a]) % len(parts)
        slots[a][target] += 1
        bypass += target > 1
    short, reach = closure(rows)
    if any(s & ~r for s, r in zip(short, reach, strict=True)):
        raise ValueError("short path outside closure")
    connected = 0
    local4 = 0
    across = 0
    largest = 0
    assigned = 0
    for i, seen in enumerate(reach):
        bit = 1 << i
        connected += (seen & ~bit).bit_count()
        local4 += (short[i] & ~bit).bit_count()
        across += (seen & ~masks[owner[i]]).bit_count()
        if not assigned & bit:
            component = bit
            for j, other in enumerate(reach):
                if (seen & (1 << j)) and (other & bit):
                    component |= 1 << j
            if component & assigned:
                raise ValueError("overlapping components")
            assigned |= component
            largest = max(largest, component.bit_count())
    result = {
        "reachable": connected,
        "within_four": local4,
        "largest_scc": largest,
        "no_in": n - incoming.bit_count(),
        "no_out": rows.count(0),
        "pairs": n * (n - 1),
        "across": across,
        "across_pairs": sum(len(p) * (n - len(p)) for p in parts),
    }
    if bridges is not None:
        target = Counter({0: 4 - bridges, 1: bridges})
        result.update(recipe_sources=sum(s == target for s in slots), bypass=bypass)
    return result


def assess(row):
    # The caller runs the original audit, including replay of every formation and removal.
    data = row["records"]
    parts = data["initial"]["parts"] or [list(growth.CELLS)]
    bridges = data["report"].get("hemispheres", {}).get("recipe", {}).get("bridges")

    def measure(phase, nonzero=False):
        edges = data[phase]["contacts"]
        return analyze(
            parts,
            ((e["source"], e["target"]) for e in edges if not nonzero or e["weight"] > 0),
            bridges,
        )

    start = measure("initial")
    if bridges is not None and (start["recipe_sources"] != 256 or start["bypass"]):
        raise ValueError("initial transition counts violate the ring")
    end = measure("final")
    if row["description"]["name"].startswith("fixed_") and end != start:
        raise ValueError("structural change in fixed control")
    return {"start": start, "end": end, "positive": measure("final", True)}


def summarize(starts):
    def metrics(v):
        return {key: median(row[key] for row in v) for key in v[0]}

    summary = {}
    for name in growth.NAMES:
        group = [s[name] for s in starts.values()]
        summary[name] = {
            stage: metrics([r[stage] for r in group]) for stage in ("start", "end", "positive")
        }
        summary[name]["modified_reach"] = sum(
            r["end"]["reachable"] != r["positive"]["reachable"] for r in group
        )
        summary[name]["disconnected"] = sum(r["start"]["largest_scc"] != 256 for r in group)
    paired = {}
    for a, b in PAIRS:
        delta = [r[a]["end"]["reachable"] - r[b]["end"]["reachable"] for r in starts.values()]
        paired[a + "-" + b] = {
            "median": median(delta),
            "wins_ties_losses": [sum((d > 0) - (d < 0) == s for d in delta) for s in (1, 0, -1)],
        }
    return {"starts": starts, "medians": summary, "paired": paired}


def evaluate(source):
    starts = {}
    engines = set()
    for expected, (seed, group) in zip(growth.SEEDS, batches(records(source)), strict=True):
        if seed != expected:
            raise ValueError("out-of-order guest")
        growth.trial(seed, group)
        engines.update(r["description"]["engine"] for r in group)
        starts[str(seed)] = {k: assess(row) for k, row in zip(growth.NAMES, group, strict=True)}
    if len(engines) != 1:
        raise ValueError("mixed guest binaries")
    return summarize(starts)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--estimates", type=Path, default=ESTIMATES)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = evaluate(args.archive)
    if args.record:
        write(args.estimates, result)
    elif result != read(args.estimates):
        raise ValueError("different structural estimates")
    print(json.dumps({k: v for k, v in result.items() if k != "starts"}, indent=2))


if __name__ == "__main__":
    main()
