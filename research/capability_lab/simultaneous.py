"""Evaluate all three goals on exactly the same circuit at each observed checkpoint."""

import argparse
from pathlib import Path
import numpy as np
from .experiment import SEEDS, Setting, settings, world, read, dump, check, signature, request
from .score import summary
from .verify import live


def goals(seed, t, record):
    check(
        t == Setting(**record["setting"])
        and record["request"] == signature(request(seed, t, all_probes=True)),
        "state mismatch",
    )
    w = world(seed)
    y = np.array(w["labels"])
    a = w["old"][32:]
    b = w["new"] if t.broad else w["new"][:32]
    c = w["change"]
    check(
        len(set(a + b + c)) == len(a + b + c) and [y[idx].mean() for idx in (a, b, c)] == [0.5] * 3,
        "disjoint balanced goals",
    )
    # At zero learning, identical initial output weights force a tie.
    hits = live(record) == y
    outputs = []
    for i, phase in enumerate(("C1", "C4", "C8"), start=2):
        peak = (hits[i, a].mean(), hits[i, b].mean(), (~hits[i, c]).mean())
        never_lost = (
            (hits[: i + 1, a].all(axis=0)).mean(),
            hits[1 : i + 1, b].all(axis=0).mean(),
            (hits[:2, c].all(axis=0) & ~hits[i, c]).mean(),
        )
        outputs.append(
            dict(
                phase=phase,
                old=float(peak[0]),
                new=float(peak[1]),
                corrected=float(peak[2]),
                minimum=float(min(peak)),
                strict=float(min(peak) == 1.0),
                history=float(min(never_lost) == 1.0),
                retained_old=float(never_lost[0]),
                retained_new=float(never_lost[1]),
                switched=float(never_lost[2]),
            )
        )
    return outputs


def evaluate(folder, out):
    specs = list(settings())
    combined = {t.tag: [] for t in specs}
    for seed in SEEDS:
        entries = read(folder / f"{seed}.json.gz")
        for t, record in zip(specs, entries, strict=True):
            combined[t.tag].append(goals(seed, t, record))
    report = {}
    for tag, group in combined.items():
        stats = {}
        for i, k in enumerate(("C1", "C4", "C8")):
            stages = [{f: v for f, v in row[i].items() if f != "phase"} for row in group]
            stats[k] = summary(stages)
            stats[k]["met_every_checked_stage"] = float(
                np.mean([all(s["strict"] for s in row[i:]) for row in group])
            )
        report[tag] = stats
    for name, obj in [("report.json", report), ("worlds.json", combined)]:
        with (out / name).open("xb") as f:
            f.write(dump(obj) + b"\n")
    print(
        "conditions with any strict success after eight passes",
        sum(t["C8"]["strict"] > 0 for t in report.values()),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    evaluate(**vars(p.parse_args()))
