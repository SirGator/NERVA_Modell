"""Descriptive diagnostic of question transfer and conversion of a pool lead into action."""

import json
from collections import Counter

import numpy as np

from sensory_organization.temporal import choose
from sensory_organization.trials import write

from .cohort import records
from .coupled import ARCHIVE, ARMS, ROOT, SEEDS, check
from .coupled_inputs import build
from .region_delay import compare

TRANSFER = ROOT / "coupled-transfer.jsonl.xz"
REPORT = ROOT / "coupled-comparison.json.gz"


def diagnostic(row, job, labels):
    # The motor cells are identical across the two lamp worlds (checked in check()).
    # A unique largest pool is a retrospective reading only. It never drives a lamp.
    trials = {g["arm"]: g["tests"] for w in row["worlds"] if not w["invert"] for g in w["groups"]}
    counts = Counter()
    for pos, label in enumerate(labels):
        kind = label["kind"]
        target = label["target"]
        desired = -2 if target is None else job["outputs"][target]
        sequences = {}
        for arm in ARMS:
            spikes = trials[arm][pos]["spikes"]
            pool = choose(sum(1 << i for i, t in spikes if 608 <= i < 640))
            triggers = [i - 675 for i, t in spikes if 675 <= i < 679]
            acted = triggers == ([] if target is None else [desired])
            counts[f"{arm}/{kind}/lead"] += pool == desired
            counts[f"{arm}/{kind}/lead_without_success"] += pool == desired and not acted
            sequences[arm] = [(i, t) for i, t in spikes if 608 <= i < 640 or i >= 675]
        for arm in (3, 5, 7, 11, 13, 14):
            counts[f"{arm}/{kind}/different_from_full"] += sequences[arm] != sequences[15]
    return counts


def summarize(known_rows, new_rows):
    results = [Counter(), Counter()]
    effects = np.empty((2, 2, len(SEEDS)))
    for index, (seed, known, new) in enumerate(zip(SEEDS, known_rows, new_rows, strict=True)):
        if known["training"] != new["training"] or any(
            a["exposure"] != b["exposure"]
            for a, b in zip(known["worlds"], new["worlds"], strict=True)
        ):
            raise ValueError("the learning history changed")
        for view, row in enumerate((known, new)):
            values = check(row, seed, transfer=bool(view))
            job, labels = build(seed, transfer=bool(view))
            results[view].update(diagnostic(row, job, labels))
            for metric, name in enumerate(("motor", "joint")):
                effects[view, metric, index] = (
                    values[15]["late"][name] - values[7]["late"][name]
                ) / 24
    draws = np.random.default_rng(33000).integers(len(SEEDS), size=(100000, len(SEEDS)))
    gain = {
        name: compare(effects[:, metric], 1, 0, draws)
        for metric, name in enumerate(("motor", "joint"))
    }
    return {"known": dict(results[0]), "new": dict(results[1]), "late_gain_difference": gain}


if __name__ == "__main__":
    result = summarize(records(ARCHIVE), records(TRANSFER))
    write(REPORT, result)
    print(json.dumps(result["late_gain_difference"], indent=2))
