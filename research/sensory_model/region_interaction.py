"""Cross action copy, motor inhibition, bridge strength and local membrane dynamics."""

import json
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path

import numpy as np

from sensory_organization.trials import digest, read, write

from .region_delay import compare
from .region_joint import GAPS, ROOT, audit, discriminated, verify_output
from .region_local import COUNTS

ARCHIVE = ROOT / "results/region-interaction.json.gz"
SEEDS = range(32900, 32924)
MASKS = range(16)
BITS = (1, 2, 4, 8)
CASES = tuple(product(SEEDS, MASKS))


def condition(mask):
    """Bit 8 in the native graph means strong local weights. Keep it set in both pauses."""
    return mask | 8, "local" if mask & 8 else "same"


def generate(binary, workers):
    def one(spec):
        seed, mask = spec
        arm, pause = condition(mask)
        args = [binary, str(seed), str(arm), pause, "true", "parts"]
        return json.loads(subprocess.check_output(args))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, CASES))


def check(records):
    """Pair same/local on identical observable histories, then check all four readouts."""
    metrics = []
    histories = {}
    for record, (seed, mask) in zip(records, CASES, strict=True):
        arm, pause = condition(mask)
        if (
            (record["seed"], record["arm"], record["pause"]) != (seed, arm, pause)
            or record["learn"] is not True
            or record["blocked"] != 0
            or record["slow_cells"] != COUNTS[pause]
        ):
            raise ValueError("unmatched arm, pause or learning condition")
        panel = record["trials"]
        cues = [(t["gap_ms"], t["row"], t["right"], t["immediate"], t["copies"]) for t in panel]
        before = (cues, record["changed"])
        if histories.setdefault((seed, arm), before) != before:
            raise ValueError("unpaired history prior to pause")
        if any(len(t["parts"]) != 4 or t["parts"][1] != t["receiver"] for t in panel):
            raise ValueError("unmatched receiver")
        score = audit(record)
        for part in (0, 2, 3):
            trials = [t | {"receiver": t["parts"][part]} for t in panel]
            others = audit(record | {"trials": trials})
            for gap in GAPS:
                score[f"part{part + 1}_{gap}"] = others[f"context_{gap}"]
        for gap in GAPS:
            channels = [verify_output(t["query"]) for t in panel if t["gap_ms"] == gap]
            for i, key in enumerate(("silent", "single", "double")):
                score[f"{key}_{gap}"] = channels.count(i) / 6
            score[f"strict_{gap}"] = int(score[f"motor_{gap}"] and channels.count(1) == 6)
        metrics.append(score)
    return metrics


def interaction(data, a, b):
    """Within each seed average the gain from b across four backgrounds, with/without a."""
    if a not in BITS or b not in BITS or a == b:
        raise ValueError("two different factors required")
    base = [m for m in MASKS if not m & (a | b)]
    return np.array(
        [np.mean([data[m | level | b] - data[m | level] for m in base], axis=0) for level in (a, 0)]
    )


def four_way(data):
    """Exploratory fourth difference. Return positive and negative sums separately."""
    return np.array(
        [sum(data[m] for m in MASKS if m.bit_count() % 2 == parity) for parity in (0, 1)]
    )


def action_group(off, on):
    if off != on:
        return "changed"
    if None in off:
        return "missing"
    return "one_key" if len(set(off)) == 1 else "two_keys"


def action_scores(records):
    """Compare matched copy-on/off template tests, conditional on actual reported cue choices."""
    groups = {
        gap: {
            group: {"n": 0, "off": 0, "on": 0, "gained": 0, "lost": 0}
            for group in ("one_key", "two_keys", "missing", "changed")
        }
        for gap in GAPS
    }
    for off, on in zip(records[::2], records[1::2], strict=True):
        panels = [{(t["gap_ms"], t["row"], t["right"]): t for t in r["trials"]} for r in (off, on)]
        for gap, row in product(GAPS, (1, 3)):
            keys = list(product((gap,), (2, row), (False, True)))
            actions = [[p[k]["immediate"]["choice"] for k in keys] for p in panels]
            vectors = [[p[k]["receiver"] for k in keys] for p in panels]
            old, new = (discriminated(v[:2], v[2:]) for v in vectors)
            counts = groups[gap][action_group(*actions)]
            counts["n"] += 1
            counts["off"] += old
            counts["on"] += new
            counts["gained"] += new and not old
            counts["lost"] += old and not new
    return groups


def summarize(records):
    metrics = check(records)
    result = {
        "digest": digest(records),
        "means": {},
        "full_minus": {},
        "interactions": {},
        "by_action": action_scores(records),
        "exploratory_four_way": {},
        "exploratory_by_pause": {
            name: action_scores([r for r in records if r["pause"] == name])
            for name in ("same", "local")
        },
    }
    draws = np.random.default_rng(32900).integers(len(SEEDS), size=(100000, len(SEEDS)))
    for key in metrics[0]:
        data = np.array([s[key] for s in metrics]).reshape(len(SEEDS), len(MASKS)).T
        result["means"][key] = data.mean(axis=1).tolist()
        if key.startswith("context_"):
            result["exploratory_four_way"][key] = compare(four_way(data), 0, 1, draws)
        if key.startswith(("context_", "motor_", "strict_", "part")):
            result["full_minus"][key] = {
                mask: compare(data, 15, mask, draws) for mask in (0, 14, 13, 11, 7)
            }
            result["interactions"][key] = {
                f"{a}x{b}": compare(interaction(data, a, b), 0, 1, draws)
                for a, b in combinations(BITS, 2)
            }
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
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
