"""Cross-visit binary stimulus readout from free01's paired offline observations."""

import gzip
import json
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
from math import comb, log, log2
from pathlib import Path

import numpy as np

from .line_inputs import OFFSETS, SIZE
from .live import physical_channels

LAGS = 5
ARMS = ("active", "off", "visual", "core", "both", "rotated", "within", "between")
PARTS = ("visual", "core", "motor", "h1", "h2", "h3", "h4")


def entropy(values):
    counts = Counter(values)
    n = counts.total()
    if not n:
        raise ValueError("empty table")
    return -sum(c / n * log2(c / n) for c in counts.values())


def information(pairs):
    a, b = zip(*pairs, strict=True)
    return entropy(a + b) - (entropy(a) + entropy(b)) / 2


def stats(pairs):
    # Responses in order bright-left, bright-right. A value of 1 votes left.
    pairs = [tuple(p) for p in pairs]
    cells = Counter(pairs)
    if not pairs or not set(cells) <= {(1, 0), (0, 1), (0, 0), (1, 1)}:
        raise ValueError("expected binary pairs")
    a, b, c, d = map(cells.__getitem__, [(1, 0), (0, 1), (1, 1), (0, 0)])
    n = len(pairs)
    disc = a + b
    expected = 0
    null = 0
    bits = information(pairs)
    for k in range(disc + 1):
        mass = comb(disc, k) / 2**disc
        perm = [(1, 0)] * k + [(0, 1)] * (disc - k) + [(1, 1)] * c + [(0, 0)] * d
        expected += mass * information(perm)
        if abs(2 * k - disc) >= abs(a - b):
            null += mass
    lower = ((a - b) / n) ** 2 / (2 * log(2))
    if not lower - 1e-12 <= bits <= 1 + 1e-12:
        raise ValueError("invalid information bound")
    return {
        "counts": [a, b, c, d],
        "correct": n + a - b,
        "bits": round(bits, 8),
        "lower": round(lower, 8),
        "entropy": round(entropy(x for pair in pairs for x in pair), 8),
        "null_bits": round(expected, 8),
        "swap_tail": round(null, 10),
    }


def classify(train, test):
    """Integer nearest-centroid rule. An exact tie always votes for the right side."""
    if train.ndim != 3 or train.shape[1] != 2 or train.shape[1:] != test.shape[1:]:
        raise ValueError("unmatched paired coordinates")
    left, right = train.sum(axis=0, dtype=np.int64)
    score = (2 * len(train) * test - left - right) @ (left - right)
    return (score > 0).astype(int).tolist()


def paired_gain(active, changed):
    """Two-sided swap reference, keeping both images in each pair together."""
    delta = [(c - d) - (a - b) for (a, b), (c, d) in zip(active, changed, strict=True)]
    distribution = Counter({0: 1})
    for x in delta:
        updated = Counter()
        for v, n in distribution.items():
            updated[v + x] += n
            updated[v - x] += n
        distribution = updated
    tail = sum(n for x, n in distribution.items() if abs(x) >= abs(sum(delta)))
    return {
        "better": sum(x > 0 for x in delta),
        "worse": sum(x < 0 for x in delta),
        "delta": sum(delta),
        "swap_tail": round(tail / 2 ** len(delta), 10),
    }


def rank(train, test):
    """Exploratory paired ranking. Both images are visible to this readout."""
    left, right = train.sum(axis=0, dtype=np.int64)
    score = (test[:, 0] - test[:, 1]) @ (left - right)
    return {"correct": int((score > 0).sum()), "ties": int((score == 0).sum())}


def features(rows, groups):
    for group in PARTS:
        if group.startswith("h"):
            x = rows["core"][..., groups[int(group[1]) - 1]]
        else:
            x = rows[group]
        total = x.sum(axis=-1, keepdims=True)
        for key, z in (("pattern", x), ("count", total), ("centered", x * x.shape[-1] - total)):
            yield f"{group}_{key}", z


def block(raw, panel, offset, *, transfer=False):
    arms = ARMS if transfer else ARMS[:2]
    values = {k: [] for k in arms}
    moves = {k: [] for k in arms}
    edits = {k: [] for k in arms}
    history = []
    reassigned = []
    for i, (pair, (_, delta)) in enumerate(zip(raw["pairs"], panel["images"], strict=True)):
        if abs(delta) < 12 or len(pair["responses"]) != 2:
            raise ValueError("bad contrast")
        oriented = pair["responses"][:: 1 if delta > 0 else -1]
        history.extend(pair["history"])
        for r in oriented:
            if set(r) != set(arms):
                raise ValueError("missing intervention")
            for arm in arms:
                if r[arm]["transfer"] != oriented[0][arm]["transfer"]:
                    raise ValueError("different weights within pair")
                trace = r[arm]["windows"]
                if len(trace) != LAGS:
                    raise ValueError("bad observation count")
                for lag, x in enumerate(trace):
                    if (
                        x["end"] != (offset + 2 * (i + 1) + lag + 1) * 50000
                        or any(x[k] for k in ("changes", "copies", "formed", "removed"))
                        or (lag > 1 and (x["arrivals"] or x["pulses"]))
                    ):
                        raise ValueError("unexpected time, input or plasticity")
        if "rotated" in arms:
            counts = [r["rotated"]["reassigned"] for r in oriented]
            if counts[0] != counts[1] or not 0 < counts[0] <= 1024:
                raise ValueError("unmatched weight rotation")
            reassigned.append(counts[0])
        for arm in arms:
            traces = [r[arm]["windows"] for r in oriented]
            edits[arm].append(oriented[0][arm]["transfer"])
            values[arm].append(traces)
            moves[arm].append(
                [
                    [
                        tuple(sorted(physical_channels("desktop-peak", raw["layout"], x)))
                        for x in trace
                    ]
                    for trace in traces
                ]
            )
    if len(history) != 4 * SIZE or raw["framework"] != panel["framework"]:
        raise ValueError("wrong number of pairs or build")
    result = {"changes": sum(history), "offset": offset, "arms": {}}
    # Reserve both members of every held-out pair. Do not select the better orientation.
    arrivals = np.array([[[x["arrivals"] for x in trace] for trace in p] for p in values["active"]])
    residual = arrivals[:, :, 1].sum(axis=1) > 0
    result.update(
        residual_pairs=[int(residual[:SIZE].sum()), int(residual[SIZE:].sum())],
        residual_arrivals=int(arrivals[:, :, 1].sum()),
        last_residual_us=max(
            (trace[1]["last_input_us"] or 0) for p in values["active"] for trace in p
        ),
    )
    reference = {}
    original = {}
    if reassigned:
        result["rotation_range"] = [min(reassigned), max(reassigned)]
        if not np.array_equal(
            np.array(edits["core"]), np.array(edits["within"]) + np.array(edits["between"])
        ):
            raise ValueError("overlapping or incomplete hemisphere subsets")
    for arm in arms:
        traces = values[arm]
        transferred = np.array(edits[arm])
        if arm == "both" and not np.array_equal(
            transferred, np.array(edits["visual"]) + np.array(edits["core"])
        ):
            raise ValueError("overlapping transfer sets")
        layers = {
            g: np.array(
                [[[x[g] for x in trace] for trace in pair] for pair in traces], dtype=np.int64
            )
            for g in ("visual", "core", "motor")
        }
        if any(
            v.shape != (2 * SIZE, 2, LAGS, n)
            for v, n in zip(layers.values(), (256, 256, 105), strict=True)
        ):
            raise ValueError("unexpected readout size")
        probes = []
        for lag in range(LAGS):
            signals = {g: v[:, :, lag, :] for g, v in layers.items()}
            labels = {}
            calibration = {}
            paired = {}
            for name, x in features(signals, panel["groups"]):
                train, test = x[:SIZE], x[SIZE:]
                if arm == "active":
                    reference[lag, name] = train
                labels[name] = classify(train, test)
                if name in ("core_pattern", "motor_pattern"):
                    calibration[name] = stats(classify(reference[lag, name], test))
                    paired[name] = rank(train, test)
            if arm == "active":
                original[lag] = labels["core_pattern"]
            scores = {key: stats(v) for key, v in labels.items()}
            shared = {}
            for a, b in combinations(PARTS[3:], 2):
                k, l = a + "_pattern", b + "_pattern"
                joint = information(
                    [
                        list(zip(u, v, strict=True))
                        for u, v in zip(labels[k], labels[l], strict=True)
                    ]
                )
                shared[a + b] = round(scores[k]["bits"] + scores[l]["bits"] - joint, 8)

            def same(p, q, lag=lag):
                return p[lag] == q[lag]

            rec = {
                "scores": scores,
                "paired_rank": paired,
                "paired_vs_active": paired_gain(original[lag], labels["core_pattern"]),
                "fixed_readout": calibration,
                "overlap_bits": shared,
                "spikes": {k: int(v[SIZE:].sum()) for k, v in signals.items()},
                "changed_pairs": sum(not same(p, q) for p, q in moves[arm][SIZE:]),
                "changed_from_active": sum(
                    not same(x, y)
                    for m, n in zip(moves[arm][SIZE:], moves["active"][SIZE:], strict=True)
                    for x, y in zip(m, n, strict=True)
                ),
                "silent": sum(not action[lag] for pair in moves[arm][SIZE:] for action in pair),
            }
            if lag:
                clean = signals["core"][~residual]
                n = SIZE - int(residual[:SIZE].sum())
                if n > 0 and n < len(clean):
                    rec["no_residual"] = stats(classify(clean[:n], clean[n:]))
            probes.append(rec)
        result["arms"][arm] = {
            "lag": probes,
            "transfer_min": transferred.min(axis=0).tolist(),
            "transfer_max": transferred.max(axis=0).tolist(),
        }
    return result


def summarize(root):
    panel = json.loads((root / "panel.json").read_bytes())
    if (
        panel["offsets"] != list(OFFSETS)
        or len(panel["images"]) != 2 * SIZE
        or sorted(i for p in panel["groups"] for i in p) != list(range(256))
    ):
        raise ValueError("invalid panel")
    ages = []
    for i in range(len(OFFSETS)):
        with gzip.open(root / f"age-{i}.json.gz") as stream:
            ages.append(block(json.load(stream), panel, OFFSETS[i], transfer=i == 2))
    return {"panel": panel, "ages": ages}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = summarize(args.root)
    with args.output.open("x") as stream:
        json.dump(result, stream, sort_keys=True, allow_nan=False)
    for age in result["ages"]:
        for name, arm in age["arms"].items():
            print(age["offset"], name, [r["scores"]["core_pattern"]["correct"] for r in arm["lag"]])
