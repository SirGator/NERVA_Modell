"""Recompute paired, seed-level summaries from the archived strict decisions."""
import argparse
from collections import Counter
import csv
from pathlib import Path

from .capture import TEST
from .study import write

ROOT = Path(__file__).parent / "results"
COHORTS = {
    "main": (741, 16, 13), "moving": (761, 12, 6), "fixed": (761, 12, 7),
    "branches": (801, 12, 6), "check_still": (821, 12, 6), "check_stimuli": (821, 12, 6),
    "control_still": (821, 12, 3), "control_stimuli": (821, 12, 3),
}


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def groups(root):
    series = {}
    for name, (first, count, number) in COHORTS.items():
        rows = table(root / (name+".csv"))
        if len(rows) != count*number or len({(r["seed"], r["arm"]) for r in rows}) != len(rows):
            raise ValueError(f"{name} has missing or repeated observations")
        origin = name.replace("control_", "check_")
        group = series.setdefault(origin, {})
        for r in rows:
            seed = int(r["seed"])
            if seed not in range(first, first+count) or seed in group.get(r["arm"], {}):
                raise ValueError(f"{name} has incorrect pairings")
            for tag in ("tissue", "eye"):
                bits = [r[tag+"_"+v] for v in TEST]
                if (any(len(b) != 9 or set(b) - set("01") for b in bits)
                        or sum(b[:6].count("1") for b in bits) != int(r[tag+"_seen"])
                        or sum(b[6:].count("1") for b in bits) != int(r[tag+"_new"])):
                    raise ValueError("incorrect retrieval counts")
            group.setdefault(r["arm"], {})[seed] = r
        if len({r["arm"] for r in rows}) != number:
            raise ValueError(f"wrong number of arms in {name}")
        for seed in range(first, first+count):
            if len({arm[seed]["initial"] for arm in group.values()}) != 1:
                raise ValueError("unmatched initial states")
    return series


def successes(r, key="tissue"):
    return int(r[key+"_seen"])+int(r[key+"_new"])


def paired(a, b):
    if a.keys() != b.keys():
        raise ValueError("mismatched seeds")
    delta = [successes(a[s])-successes(b[s]) for s in a]
    return (sum(x > 0 for x in delta), delta.count(0), sum(x < 0 for x in delta))


def summarize(series):
    result = []
    for name, arms in series.items():
        ref = "branched" if name == "branches" else "compact"
        for arm, runs in arms.items():
            pos, tie, neg = paired(runs, arms[ref])

            def total(key):
                return sum(int(r[key]) for r in runs.values())

            def remembered(a, b, positions):
                return sum(r[a][i] == r[b][i] == "1" for r in runs.values() for i in positions)

            result.append(dict(series=name, arm=arm, trials=36*len(runs),
                               eye=total("eye_seen")+total("eye_new"),
                               tissue=total("tissue_seen")+total("tissue_new"), novel=total("tissue_new"),
                               **{v: sum(r["tissue_"+v].count("1") for r in runs.values()) for v in TEST},
                               silent=total("silent"), saturated=total("saturated"),
                               selective=total("tissue_selective"), rest=total("rest"),
                               early_A=remembered("fastA", "fastA", (0, 1)),
                               kept_A=remembered("fastA", "fastC", (0, 1)),
                               kept_B=remembered("fastB", "fastC", (2, 3)),
                               early_C=remembered("fastC", "fastC", (4, 5)),
                               all_early=remembered("fastC", "fastC", range(6)),
                               all_late=remembered("fullC", "fullC", range(6)),
                               all_six=sum(r["fastC"] == "111111" for r in runs.values()),
                               kept_six=sum(r["fastA"][:2]+r["fastB"][2:4]+r["fastC"] == "1"*10
                                           for r in runs.values()),
                               reference=ref, better=pos, tie=tie, worse=neg))
    return result


def main(root, output):
    series = groups(root)
    rows = summarize(series)
    write(output, rows)
    for name in ("check_still", "check_stimuli"):
        arms = series[name]
        for ref in ("repeated", "repeated_no_gain_frozen", "repeated_no_gain_fixed_eye", "compact"):
            print(name, "repeated_no_gain vs", ref, paired(arms["repeated_no_gain"], arms[ref]))
    counts = Counter()
    for r in table(root / "attention.csv"):
        counts[r["arm"]] += int(r["strict"])
    print("context switches", counts)
    print("complete six-way retention", sum(r["kept_six"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    main(args.root, args.output)
