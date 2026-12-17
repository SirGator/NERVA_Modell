"""Independently reconstruct the native recency credits from confirmed physical receipts."""

import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

from baby0.vm import require
from neural_scaling import runner

from . import study


MASK = (1 << 64) - 1
STEP = np.float32(0.0018)
BOUND = np.float32(0.0054)
DECAY = np.float32(0.92)


def fields():
    seed = 0x5207B765AB991999
    result = []
    for y in range(8):
        for x in range(8):
            pool = tuple((row * 8 + col) * 6 + address
                         for row in range(min(y, 6), min(y, 6) + 2)
                         for col in range(min(x, 6), min(x, 6) + 2) for address in range(6))
            for _ in range(24):
                feature = []
                while len(feature) < 3:
                    seed = (seed + 0x9E3779B97F4A7C15) & MASK
                    mixed = ((seed ^ (seed >> 30)) * 0xBF58476D1CE4E5B9) & MASK
                    mixed = ((mixed ^ (mixed >> 27)) * 0x94D049BB133111EB) & MASK
                    address = pool[(mixed ^ (mixed >> 31)) % len(pool)]
                    if all(address // 2 != other // 2 for other in feature):
                        feature.append(address)
                result.append(frozenset(feature))
    return tuple(result)


@lru_cache(maxsize=256)
def active(support):
    return tuple(index for index, feature in enumerate(PATTERNS) if feature.issubset(support))


PATTERNS = fields()


def confirm(row):
    receipt = row["receipt"]
    if not receipt["copy"]:
        return None
    require(len(receipt["copy"]) == 1, "unexpected multitarget motor copy")
    time, port = receipt["copy"][0]
    require(time == 46_000 and port == receipt["motor"], "copy timing or identity mismatch")
    # The effect-report cell adds 100 µs and its observation input adds 200 µs.
    return port if any(3_000 <= t + 300 - (time + 10) <= 6_500 for t, _ in receipt["sensory"]) else None


def check(session, table):
    arm = session["arm"]
    if arm == "uniform":
        return Counter()
    require(all(row["recency"] == {"weight": [0.] * 4, "changes": [0] * 4}
                for row in session["practice"]), "credit in archived practice")
    weights = np.zeros((4, len(PATTERNS)), dtype=np.float32)
    result = Counter()
    for row in session["rows"]:
        support = frozenset(address for _, address in table.coarse[row["before"]])
        chosen = tuple(range(112)) if arm == "motor_only" else active(support)
        report = row["proposal"]["recency"]
        require(report["features"] == len(chosen), "receptive coincidence count changed")
        before = weights.copy()
        if arm in ("intact", "motor_only"):
            np.multiply(weights, DECAY, out=weights)
            port = confirm(row)
            if port is not None:
                weights[port, chosen] = np.minimum(weights[port, chosen] + STEP, BOUND)
                result["confirmed"] += 1
        predicted_mass = np.cumsum(weights, axis=1, dtype=np.float32)[:, -1]
        evidence = row["receipt"]["recency"]
        require(np.allclose(predicted_mass, evidence["weight"], rtol=0., atol=0.000002),
                f"local recency weight did not match at {session['order']} {session['seed']} {arm} step {row['step']}")
        require(np.count_nonzero(weights != before, axis=1).tolist() == evidence["changes"],
                "number of changed contextual contacts diverged")
        result["audited"] += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partial", type=Path, nargs="*", help="private completed trial files for a running batch")
    args = parser.parse_args()
    tables, _, _ = study.inputs()
    series = (map(runner.load, args.partial) if args.partial is not None
              else runner.load(study.ARCHIVE)["sessions"])
    counts = Counter()
    for session in series:
        counts.update(check(session, tables[session["order"]]))
    print(dict(counts))


if __name__ == "__main__":
    main()
