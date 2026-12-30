"""Independently verify all two-field selections, single-field clones and joint criteria."""

from argparse import ArgumentParser
from collections import Counter
from itertools import chain, combinations
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.trials import read

from .audit_dual_pilot import combined, equal_selection, same_network
from .audit_glyph_roles import INDEX, PANELS, banks
from .audit_retinal_roles import measurements
from .audit_selectivity import assess
from .cohort import batches, records

EXCLUDED = {31100, 31106, 31111, 31117, 31123, 31129, 31134}
CONDITIONS = {
    "clone": ("paired", False),
    "selected": ("legacy", True),
    "flipped": ("legacy", False),
}


def audit(rows, x, retina, raster, controls):
    old = measurements(retina)
    signals = banks(raster)
    for k in ("paired", "legacy"):
        signals[INDEX, k] = old[k]
    totals = Counter()
    schedule = {
        n + j: (n, k, "".join(s))
        for n, k in {31100: INDEX, **PANELS}.items()
        for j, s in enumerate(combinations(INDEX, 4))
        if n + j not in EXCLUDED
    }
    references = (
        s
        for s in controls
        if s["description"]["name"] == "paired" and s["description"]["seed"] not in EXCLUDED
    )
    for n, (seed, block), source in zip(schedule, batches(rows), references, strict=True):
        first, group, taught = schedule[n]
        r = x["groups"][group]
        if n != seed or source["description"]["seed"] != n or taught != r["assignments"][str(n)]:
            raise ValueError("unmatched start")
        entries = {t["description"]["name"]: t for t in block}
        if set(entries) != set(CONDITIONS) or len(block) != 3:
            raise ValueError("unexpected projection")
        for k, (second, reverse) in CONDITIONS.items():
            row = entries[k]
            spec = row["description"]["spec"]
            cfg = spec["config"]
            if (
                (spec["program"], spec["first"], spec["second"]) != ("SS", "paired", second)
                or cfg["dual"] != {"routing": "segregated", "reverse": reverse}
                or (cfg["low"], cfg["high"]) != (0.260, 0.405)
            ):
                raise ValueError("wrong assembly")
            signal = combined(signals[group, "paired"], signals[group, second])
            scores, hits = assess(row, totals, first, signals=signal, ordered=True)
            assert_equal(scores, r["starts"][str(n)][k])
            if r["by_sign"][str(n)][k] != hits:
                raise ValueError("different grouping")
        same_network(entries["clone"]["records"], source["records"], totals)
        equal_selection(entries["selected"]["records"], entries["flipped"]["records"], totals)
    contrasts = []
    for group in (INDEX, *PANELS.values()):
        ref = x["groups"][group]
        tested = [str(i) for i, (_, g, _) in schedule.items() if group == g]
        if set(ref["starts"]) != set(tested) or set(ref["means"]) != set(CONDITIONS):
            raise ValueError("unexpected panel")
        av = ref["means"]
        for k, metrics in av.items():
            assert_equal(
                metrics,
                {field: mean(ref["starts"][i][k][field] for i in tested) for field in metrics},
            )
        change = {f: av["selected"][f] - av["clone"][f] for f in av["selected"]}
        assert_equal(change, x["means"][group])
        contrasts.append(change["balanced"])
    if x["passed"] != (round(min(contrasts), 12) >= 0.01):
        raise ValueError("wrong comparison")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    source = Path(__file__).parent / "results"
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--results", type=Path, default=source)
    a = p.parse_args()

    def data(name):
        return records(a.results / (name + ".jsonl.xz"))

    controls = chain(data("retinal-calibrated"), data("glyph-roles"))
    print(
        audit(
            records(a.archive),
            read(a.estimates),
            data("retinal-field"),
            data("glyph-field"),
            controls,
        )
    )
