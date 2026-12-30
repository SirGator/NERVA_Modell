"""Cross four interventions in the regular visual VM model and audit the held-out probes."""

import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from sensory_organization.trials import digest, read, write

ROOT = Path(__file__).resolve().parent
BINARY = ROOT.parent / "target/region-joint/release/examples/region_joint"
ARCHIVE = ROOT / "results/region-joint.json.gz"
SEEDS = range(32600, 32624)
ARMS = range(17)
GAPS = (16, 80)
FACTORS = {1: "context_16", 2: "single", 4: "context_16", 8: "context_80"}


def generate(binary, workers):
    def one(spec):
        seed, arm = spec
        row = json.loads(subprocess.check_output([binary, str(seed), str(arm)]))
        if (row["seed"], row["arm"]) != spec:
            raise ValueError("wrong condition")
        return row

    rows = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for record in pool.map(one, product(SEEDS, ARMS)):
            rows.append(record)
            if record["arm"] == 16:
                print("complete", record["seed"], len(rows), flush=True)
    return rows


def verify_output(value):
    """Independently replay both count and first-spike tie breakers for A/D."""
    pulses = value["pulses"]
    counts = Counter(c for c, t in pulses)
    if any(c not in (1, 3) or not 0 <= t < 50000 for c, t in pulses):
        raise ValueError("invalid motor pulse")
    ranking = {c: (n, -min(t for k, t in pulses if c == k)) for c, n in counts.items()}
    leaders = [c for c, r in ranking.items() if r == max(ranking.values())]
    winner = leaders[0] if len(leaders) == 1 else None
    if value["choice"] != winner:
        raise ValueError("choice disagrees with motor events")
    return len(counts)


def discriminated(templates, probes):
    def distance(x, y):
        return sum((a - b) ** 2 for a, b in zip(x, y, strict=True))

    return all(
        distance(p, templates[i]) < distance(p, templates[1 - i]) for i, p in enumerate(probes)
    )


def stable(pairs):
    return set(pairs[0]) == {1, 3} and all(pair == pairs[0] for pair in pairs[1:])


def audit(record):
    arm = record["arm"]
    expected = [0, 0] if arm == 16 else [64 if arm & 4 else 32, 0 if arm & 8 else 32]
    if record["strong_bridges"] != expected or (record["cells"], record["contacts"]) != (518, 2080):
        raise ValueError("unmatched architecture")
    if not 0 <= record["changed"] <= 2064:
        raise ValueError("invalid number of modified weights")
    arrivals = [
        [c, t, 0x3F800000] for t in range(5000, 50000, 5000) for c in range(256) if 6 <= c % 16 < 10
    ]
    if record["input"] != arrivals:
        raise ValueError("common image spike train mismatch")
    rows = {}
    motor = Counter()
    for trial in record["trials"]:
        key = (trial["gap_ms"], trial["row"], trial["right"])
        if (
            key in rows
            or len(trial["receiver"]) != 64
            or any(type(v) != int or not 0 <= v <= 4 for v in trial["receiver"])
        ):
            raise ValueError("invalid receiver panel")
        rows[key] = trial
        channels = verify_output(trial["immediate"])
        verify_output(trial["query"])
        if trial["copies"] != 3 * int(trial["immediate"]["choice"] is not None):
            raise ValueError("unexpected number of action-copy arrivals")
        if key[0] == 16:
            motor[channels] += 1
            motor["selected"] += trial["immediate"]["choice"] is not None
    if set(rows) != set(product(GAPS, (2, 1, 3), (False, True))):
        raise ValueError("incomplete test panel")
    for row, right in product((2, 1, 3), (False, True)):
        if rows[16, row, right]["immediate"] != rows[80, row, right]["immediate"]:
            raise ValueError("unpaired cue")
    results = {
        "single": motor[1] / 6,
        "double": motor[2] / 6,
        "silent": motor[0] / 6,
        "selected": motor["selected"] / 6,
        "changes": record["changed"],
    }
    results["cue_stable"] = int(
        stable(
            [
                [rows[16, row, right]["immediate"]["choice"] for right in (False, True)]
                for row in (2, 1, 3)
            ]
        )
    )
    for gap in GAPS:
        signals, choices = [], []
        for row in (2, 1, 3):
            pair = [rows[gap, row, right] for right in (False, True)]
            signals.append([v["receiver"] for v in pair])
            choices.append([v["query"]["choice"] for v in pair])
        results[f"context_{gap}"] = sum(discriminated(signals[0], p) for p in signals[1:]) / 2
        results[f"distinct_{gap}"] = sum(x != y for x, y in signals) / 3
        results[f"motor_{gap}"] = int(stable(choices))
        results[f"query_{gap}"] = sum(x is not None for pair in choices for x in pair) / 6
        results[f"different_{gap}"] = sum(set(p) == {1, 3} for p in choices) / 3
    return results


def paired(values, bit):
    """Use one independent contrast per initialization, averaging the eight backgrounds."""
    return [(v[m | bit] - v[m]) for v in values for m in range(16) if not m & bit]


def summarize(records):
    import numpy as np

    if [(r["seed"], r["arm"]) for r in records] != list(product(SEEDS, ARMS)):
        raise ValueError("wrong or reordered cohort")
    metrics = [audit(r) for r in records]
    rng = np.random.default_rng(32600)
    starts = rng.integers(len(SEEDS), size=(100000, len(SEEDS)))
    result = {"digest": digest(records), "primary": {}, "means": {}}
    for key in metrics[0]:
        data = np.array([v[key] for v in metrics]).reshape(len(SEEDS), len(ARMS))
        result["means"][key] = data.mean(axis=0).tolist()
        for bit, metric in FACTORS.items():
            if key != metric:
                continue
            delta = np.array(paired(data, bit)).reshape(len(SEEDS), 8).mean(axis=1)
            lo, hi = np.quantile(delta[starts].mean(axis=1), [0.025, 0.975])
            result["primary"][bit] = {
                "metric": key,
                "mean_0": float(data[:, [m for m in range(16) if not m & bit]].mean()),
                "mean_1": float(data[:, [m for m in range(16) if m & bit]].mean()),
                "delta": float(delta.mean()),
                "lo": float(lo),
                "hi": float(hi),
                "signs": [int((np.sign(delta) == s).sum()) for s in (1, 0, -1)],
            }
    return result


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--binary", type=Path, help="Recompute all runs and verify or write the archive"
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.binary:
        rows = generate(args.binary, args.workers)
        summary = summarize(rows)
        write(args.archive, rows)
    else:
        summary = summarize(read(args.archive))
    print(json.dumps(summary, indent=2, allow_nan=False))
