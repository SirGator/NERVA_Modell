"""Measure distinguishability externally, including failures under equal-dose controls."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from baby1_copy.sensory_effect.analysis import representations
from neural_scaling import runner
from selectivity.tables import write

from .. import capture as physical
from .. import sensor
from .capture import BASELINE, GRIDS, MANIFEST, RESULTS, sources

PRIMARY = "difference_8"


def first(code):
    if not code or (len(code) > 1 and code[0][0] == code[1][0]):
        return None
    return code[0][1]


def measure(a, b, wait):
    x, y, z = (representations(code) for code in (a, b, wait))
    both = bool(a and b)
    quiet = not wait
    distinct = x["carriers"] != y["carriers"]
    success = bool(both and distinct and quiet)
    same = len(a) == len(b)
    separate = (first(a), first(b))
    unique = None not in separate and quiet
    return {
        "pulses_a": len(a), "pulses_b": len(b), "pulses_wait": len(wait),
        "quiet": int(quiet), "both": int(both), "equal": int(same and both),
        "equal_exact": int(same and both and x["exact"] != y["exact"]),
        "strict": int(success), "equal_strict": int(same and success),
        "unique_first": int(unique), "first_strict": int(unique and separate[0] != separate[1]),
        "delta_us": abs(a[0][0] - b[0][0]) if both else None,
        **{"ab_" + k: int(x[k] != y[k]) for k in sensor.CODES},
        **{"triplet_" + k: int(len({x[k], y[k], z[k]}) == 3) for k in sensor.CODES},
    }


def triplets(manifest, archive):
    require(archive["sources"] == sources(), "changed plan, host or physical cohort")
    old = runner.load(BASELINE)
    require(old["inputs"] == runner.digest(manifest), "wrong physical trajectories")
    groups = defaultdict(dict)
    for (key, _), record, ref in zip(sensor.branches(manifest), archive["records"],
                                     old["records"], strict=True):
        require(list(key) == record["branch"] == ref["branch"], "trajectory order")
        variants = record["variants"]
        require(set(variants) == set(GRIDS) and variants["8x8"] == ref["responses"],
                "missing grid or 8x8 replay mismatch")
        for grid, steps in variants.items():
            for step, original in zip(steps, ref["responses"], strict=True):
                require(step["changes"]["pixels"] == original["changes"]["pixels"],
                        "changes in physical input")
                if key[3:] == ("wait", "wait"):
                    require(step["actual"] == step["repeat"] and not step["changes"]["pixels"],
                            "physical wait changed pixels or responses")
            groups[(grid, *key[:3])][key[3:]] = steps
    for (grid, scene, split, prefix), patterns in groups.items():
        for previous in (None, "a", "b"):
            triplet = sensor.select_triplet(patterns, previous)
            for mode in sensor.MODES:
                yield {
                    "grid": grid, "scene": scene, "split": split, "prefix": prefix,
                    "mode": mode, "previous": previous or "start",
                    "step": 1 if previous is None else 2,
                }, tuple(p[mode] for p in triplet)


def phases(cases):
    """Post hoc diagnostic of a common displacement relative to the 250 µs bins."""
    groups = defaultdict(list)
    for fields, (a, b, _) in cases:
        if fields["mode"] == PRIMARY and fields["split"] == "transfer":
            groups[fields["grid"], fields["step"]].append((a, b))
    for (grid, step), pairs in groups.items():
        hits = []
        for offset in range(250):
            def bins(code):
                return sorted(((t + offset) // 250, i) for t, i in code)
            hits.append(sum(bins(a) != bins(b) for a, b in pairs))
        yield {
            "grid": grid, "step": step, "pairs": len(pairs),
            "phase_zero": hits[0], "phase_plus_one": hits[1],
            "min_hits": min(hits), "max_hits": max(hits),
            "all_pairs_distinct": hits.count(len(pairs)),
            "no_pair_distinct": hits.count(0), "phases": len(hits),
            "distinct_total": sum(hits), "tested_total": len(pairs) * len(hits),
        }


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        key = (row["grid"], row["split"], row["mode"], row["step"])
        groups[key].append(row)
    for (grid, split, mode, step), items in groups.items():
        require(len(items) == 16 * step, "unexpected comparison count")
        offsets = [r["delta_us"] for r in items if r["delta_us"] is not None]
        yield {
            "grid": grid, "split": split, "mode": mode, "step": step, "n": len(items),
            **{name: sum(r[name] for r in items) for name in measure([], [], [])
               if name != "delta_us"},
            "median_delta_us": median(offsets) if offsets else None,
        }


def analyze(archive):
    manifest = physical.verify(runner.load(MANIFEST))
    cases = list(triplets(manifest, archive))
    rows = [{**fields, **measure(*codes)} for fields, codes in cases]
    summary = list(summarize(rows))
    require(len(rows) == 960 and len(summary) == 40, "incomplete design")
    primary, = [r for r in summary if (r["grid"], r["split"], r["mode"], r["step"]) ==
                ("16x4", "transfer", PRIMARY, 1)]
    gate = {k: primary[k] for k in ("grid", "split", "mode", "step", "n", "strict", "quiet")}
    gate["passed"] = gate["strict"] >= 12 and gate["quiet"] == gate["n"]
    return {"gate": [gate], "summary": summary, "comparisons": rows,
            "phase_exploratory": list(phases(cases))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=RESULTS)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    tables = analyze(runner.load(args.root / "observations.json.gz"))
    with TemporaryDirectory() as work:
        for name, table in tables.items():
            dest = args.root / (name + ".csv")
            temp = Path(work) / dest.name if args.verify else dest
            write(temp, table)
            if args.verify:
                require(temp.read_bytes() == dest.read_bytes(), f"mismatch in {name}")
    print(tables["gate"][0])


if __name__ == "__main__":
    main()
