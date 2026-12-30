"""Distinguish restoration of actual losses from aggregate improvement."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from .estimates import estimate
from .interference import CROSSES, switches
from .trials import read, write


def summary(data, estimates):
    recovered = Counter()
    seen = set()
    for r in data:
        d = r["description"]
        if d["spec"]["learning"] != "both":
            continue
        seed = d["seed"]
        key = (seed, d["spec"]["swap"])
        if key in seen:
            raise ValueError("duplicate refresher")
        seen.add(key)
        panels = {
            w: {m["step"]: m for m in o["response"]["series"]} for w, o in enumerate(r["records"])
        }
        b = switches(seed, panels, "b", 72)
        a = switches(seed, panels, "b", 108)
        gained = {}
        losses = {k for k in b if b[k] and not a[k]}
        for tag in CROSSES:
            fork = {w: {108: {"responses": p[108]["cross"][tag]}} for w, p in panels.items()}
            x = switches(seed, fork, "b", 108)
            gained[tag] = {k for k in losses if x[k]}
            recovered[tag] += len(gained[tag])
        if gained["release"] or gained["old_both"] != losses:
            raise ValueError("failed restoration or non-reversible assay")
        recovered["either"] += len(gained["old_inner"] | gained["old_motor"])
        recovered["both_alone"] += len(gained["old_inner"] & gained["old_motor"])
    starts = estimates["starts"]
    if seen != {(int(s), i) for s in starts for i in range(2)}:
        raise ValueError("missing refresher")
    values = [starts[k] for k in sorted(starts)]
    comparisons = {}
    for k, l in [
        ("inner", "motor"),
        ("old_motor", "old_inner"),
        ("inner", "both"),
        ("motor", "both"),
        ("both", "baseline"),
        ("both_follow", "both"),
    ]:
        comparisons[k + "-" + l] = {
            f: estimate([v[k][f] - v[l][f] for v in values]) for f in ("a", "b", "b_kept", "both")
        }
    means = {k: {f: mean(x[k][f] for x in values) for f in r} for k, r in values[0].items()}
    if recovered["old_both"] != round(means["both"]["b_lost"] * 24 * len(values)):
        raise ValueError("losses differ from previous tally")
    return {"recovered": dict(recovered), "means": means, "contrasts": comparisons}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ("archive", "estimates", "report"):
        p.add_argument(k, type=Path)
    args = p.parse_args()
    result = summary(read(args.archive), read(args.estimates))
    write(args.report, result)
    print(result["recovered"])
