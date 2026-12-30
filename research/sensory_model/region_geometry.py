"""Identify initial core links that local growth cannot replace at the same endpoints."""

from argparse import ArgumentParser
from math import comb, dist
from statistics import median

from sensory_organization.trials import read, write

from . import audit_visual_growth as growth
from .cohort import batches, records
from .visual_growth import ARCHIVE

ESTIMATES = ARCHIVE.with_name("region-neighbors.json.gz")


def missing_probability(total, degree, block):
    """Fixed positions, uniformly shuffled labels, conditioning on the source's label."""
    if not 0 <= degree < total or not 1 <= block < total:
        raise ValueError("invalid neighborhood or part size")
    return comb(total - 1 - degree, block) / comb(total - 1, block)


def measure(data, near):
    start = data["initial"]
    parts = start["parts"] or [list(growth.CELLS)]
    owner = {c: i for i, p in enumerate(parts) for c in p}
    old = growth.links(start)
    new = growth.links(data["final"])
    far = {i for i, e in old.items() if e["target"] not in near[e["source"]]}
    if any(e["target"] not in near[e["source"]] for i, e in new.items() if i not in old):
        raise ValueError("new contact outside search radius")
    out = {
        "outside": len(far),
        "lost_outside": len(far - new.keys()),
        "lost": len(old.keys() - new.keys()),
    }
    if len(parts) == 1:
        return out

    def bridges(edges):
        return {
            e["source"]: i
            for i, e in edges.items()
            if (owner[e["target"]] - owner[e["source"]]) % len(parts) == 1
        }

    initial = bridges(old)
    final = bridges(new)
    if initial.keys() != owner.keys():
        raise ValueError("initial ring needs one bridge per source")
    excluded = set()
    expected = 0
    for i, part in enumerate(parts):
        following = set(parts[(i + 1) % len(parts)])
        for src in part:
            expected += missing_probability(len(owner), len(near[src]), len(following))
            if near[src].isdisjoint(following):
                excluded.add(src)
    if any(initial[s] not in far or (s in final and initial[s] != final[s]) for s in excluded):
        raise ValueError("inconsistent next-part contact")
    return out | {
        "bridges_outside": sum(i in far for i in initial.values()),
        "lost_bridges_outside": sum(i in far and i not in new for i in initial.values()),
        "no_candidate": len(excluded),
        "expected_missing": expected,
        "lost_without_candidate": len(excluded - final.keys()),
        "without_next": len(owner.keys() - final.keys()),
    }


def evaluate():
    out = {}
    for s, (seed, rows) in zip(growth.SEEDS, batches(records(ARCHIVE)), strict=True):
        if s != seed:
            raise ValueError("wrong start")
        growth.trial(s, rows)
        ref = rows[0]["records"]["initial"]
        pos = {x["id"]: x["position"] for x in ref["cells"]}
        # Include ambiguous boundary pairs on the conservative side.
        near = {
            u: {v for v in pos if u != v and dist(pos[u], pos[v]) <= growth.RADIUS} for u in pos
        }
        out[str(seed)] = {
            k: measure(r["records"], near) for k, r in zip(growth.NAMES, rows, strict=True)
        }
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    starts = evaluate()
    if args.record:
        write(ESTIMATES, starts)
    elif read(ESTIMATES) != starts:
        raise ValueError("different geometric estimates")
    for k in growth.NAMES:
        values = [r[k] for r in starts.values()]
        print(k, {j: round(median(v[j] for v in values), 2) for j in values[0]})
