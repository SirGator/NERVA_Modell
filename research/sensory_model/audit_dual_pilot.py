"""Cross-check every motor wire and demand exact equivalence with a repeated visual measurement."""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal, observed
from sensory_organization.trials import read

from .audit_retinal_roles import measurements
from .audit_selectivity import assess
from .cohort import batches, records

SEEDS = (31100, 31106, 31111, 31117, 31123, 31129, 31134)
CLONES = ("paired", "legacy", "single", "focal")
ROUTES = ("segregated", "mixed", "blocks", "interleaved")


def combined(first, second):
    if set(first) != set(second):
        raise ValueError("unmatched inputs")
    return {i: p + (second[i] << 128) for i, p in first.items()}


def same_network(rows, baseline, totals):
    mask = (1 << 675) - 1
    for new, old in zip(rows, baseline, strict=True):
        twin, one = new["response"], old["response"]
        if twin["weights"] != one["weights"] or twin["boundaries"] != one["boundaries"]:
            raise ValueError("duplicating the measurement changed learning")
        for kind in ("training", "tests"):
            for z, t in zip(twin[kind], one[kind], strict=True):
                primary = {at: spikes & mask for at, spikes in observed(z).items() if spikes & mask}
                if primary != observed(t) or z["changes"] != t["changes"]:
                    raise ValueError("changed original spike or update")
                totals["equivalent"] += 1


def equal_selection(rows, baseline, totals):
    for new, old in zip(rows, baseline, strict=True):
        a, b = new["response"], old["response"]
        if a["weights"][0] != b["weights"][0] or a["weights"][2] != b["weights"][2]:
            raise ValueError("different temporal or predictive learning")
        # A late response can feed the inhibitory guard in retrieval. The
        # shared selection must be identical through the visual release.
        for kind in ("training", "tests"):
            for z, t in zip(a[kind], b[kind], strict=True):
                if {k: v for k, v in observed(z).items() if k <= 7901} != {
                    k: v for k, v in observed(t).items() if k <= 7901
                }:
                    raise ValueError("unequal access to sensory evidence")
                totals["same_before_motor"] += 1


def audit(rows, x, retina, controls):
    signals = measurements(retina)
    totals = Counter()
    pairs = {name: (name, name, "mixed", False) for name in CLONES}
    pairs.update(
        {
            r + ("-reverse" if side else ""): ("paired", "legacy", r, side)
            for r in ROUTES
            for side in (False, True)
        }
    )
    singles = {
        (n, item["description"]["name"]): item["records"]
        for n, block in batches(controls)
        if n in SEEDS
        for item in block
    }
    groups = list(combinations("imcxhry", 4))
    if x["assignments"] != {str(n): "".join(groups[n - 31100]) for n in SEEDS}:
        raise ValueError("unexpected sign rotation")
    for start, (n, block) in zip(SEEDS, batches(rows), strict=True):
        if start != n or len(block) != len(pairs):
            raise ValueError("incomplete paired experiment")
        by_name = {q["description"]["name"]: q for q in block}
        for key, (a, b, route, reverse) in pairs.items():
            row = by_name[key]
            spec = row["description"]["spec"]
            settings = spec["config"]
            if (
                (spec["first"], spec["second"]) != (a, b)
                or settings["dual"] != {"routing": route, "reverse": reverse}
                or (settings["low"], settings["high"]) != (0.225, 0.37)
            ):
                raise ValueError("unplanned visual routing")
            measurements_by_sign = combined(signals[a], signals[b])
            ratios, hits = assess(row, totals, 31100, signals=measurements_by_sign, ordered=True)
            assert_equal(ratios, x["starts"][str(n)][key])
            if hits != x["by_sign"][str(n)][key]:
                raise ValueError("different per-letter outcome")
            if a == b:
                same_network(row["records"], singles[n, key], totals)
            elif key != "mixed":
                equal_selection(row["records"], by_name["mixed"]["records"], totals)
    for k in pairs:
        values = x["means"][k]
        assert_equal(values, {m: mean(x["starts"][str(n)][k][m] for n in SEEDS) for m in values})
    return dict(totals)


if __name__ == "__main__":
    base = Path(__file__).parent / "results"
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--retina", type=Path, default=base / "retinal-field.jsonl.xz")
    p.add_argument("--controls", type=Path, default=base / "retinal-roles.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina), records(a.controls)))
