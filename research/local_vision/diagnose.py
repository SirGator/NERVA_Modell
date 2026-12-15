"""Post-hoc distinction between losing within-pair separation and losing alignment."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from fixed_vision.analysis import LAYERS, require
from fixed_vision.effects import rows
from selectivity.tables import write


def diagnose(folder):
    grouped = defaultdict(Counter)
    samples = {(r["id"], r["layer"], r["view"]): r for r in rows(folder / "trials.csv.gz")}
    for (name, layer, view), row in samples.items():
        ref = samples[name, layer, "one" if view == "one_two" else "shift"]
        key = row["series"], row["mode"], row["arm"], layer, view
        counts = grouped[key]
        a, b = int(ref["rest_separated"]), int(row["rest_separated"])
        matched = int(row["rest"])
        require(matched <= a * b, "alignment without two valid codes")
        counts.update(
            {
                "pairs": 1,
                "reference": a,
                "query": b,
                "both": a * b,
                "aligned": matched,
                "misaligned": a * b - matched,
                "acquired": int(row["acquired"]),
            }
        )
    baseline = {}
    comparisons = 0
    controls = {row["id"] for row in samples.values() if row["arm"] == "frozen"}
    for win in rows(folder / "windows.csv.gz"):
        if win["id"] not in controls:
            continue
        key = win["id"], win["view"], win["side"]
        code = tuple(win[k] for k in LAYERS)
        if win["stage"] == "pre":
            baseline[key] = code
        if win["stage"] in ("rest", "late"):
            require(code == baseline[key], "frozen dynamics differ after quiet")
            comparisons += 1
    require(comparisons == 2 * len(baseline), "missing frozen comparisons")
    write(
        folder / "joint.csv",
        [
            dict(series=s, mode=m, arm=a, layer=l, view=v, **counts)
            for (s, m, a, l, v), counts in grouped.items()
        ],
    )
    print("verified frozen masks", comparisons)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    diagnose(p.parse_args().folder)
