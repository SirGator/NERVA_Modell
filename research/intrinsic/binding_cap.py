"""H129 supplement. Locate exact channel collisions before generating spikes.

Recompute full-screen rate differences at five fixed global gains from real
training input pairs. These are counterfactual rates, never fed to a network.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .binding_exposure import ARMS, TARGETS
from .pool_check import CHANGE, SIDE, rates
from .terminal_audit import pixels, read

DIVISORS = (1, 2, 4, 8, 16)


def variants(after, before):
    """Match the f32, f64, f32 operations of hundred/pool.rs in order."""
    d = after-before
    delta = np.stack((np.maximum(d, 0), np.maximum(-d, 0))).ravel()
    initial = (delta*np.float32(120)).astype(np.float64)
    series = {}
    for div in DIVISORS:
        raw = (initial*(CHANGE/div)).astype(np.float32)
        series[div] = np.minimum(np.float32(120), raw)
        if div > 1:
            require(np.array_equal(np.minimum(120, 2*series[div]), series[div//2]), "non-nested response")
    require(np.array_equal(series[1], rates(after, before, "mixed")[0][1:].ravel()), "original rate")
    return series


def patterns(examples):
    groups = defaultdict(list)
    for event, vector in examples:
        groups[vector.tobytes()].append(event)
    conflicts = []
    for group in groups.values():
        labels = Counter(r["key"] for r in group)
        if len(labels) > 1:
            conflicts.append(dict(keys=dict(labels), events=[r["id"] for r in group]))
    return dict(n=len(examples), unique=len(groups), conflicts=conflicts,
                ambiguous=sum(len(g["events"]) for g in conflicts),
                unavoidable=sum(len(g["events"])-max(g["keys"].values()) for g in conflicts))


def predict(history, current):
    """Blind distance ranking. Distinct actions tied for first incur an abstention."""
    matrix = np.asarray([vector for _, vector in history], dtype=np.float64)
    result = []
    for q, x in current:
        if q["own"]:
            continue
        indexes = [i for i, (e, _) in enumerate(history)
                   if e["arm"] in ("shift", "fast") or
                   (e["arm"] == q["arm"] and e["episode"] < q["episode"])]
        cost = np.abs(matrix[indexes]-x).sum(axis=1)
        best = cost.min()
        labels = sorted({history[i][0]["key"] for i, d in zip(indexes, cost, strict=True) if d == best})
        result.append(dict(id=q["id"], target=q["key"], labels=labels, distance=float(best),
                           hz=float(x.sum(dtype=np.float64)), arm=q["arm"]))
    return result


def tally(votes):
    return dict(n=len(votes), hits=sum(r["labels"] == [r["target"]] for r in votes),
                abstained=sum(len(r["labels"]) > 1 for r in votes),
                exact=sum(r["distance"] == 0 for r in votes),
                mean_hz=sum(r["hz"] for r in votes)/len(votes))


def analyze(root, source):
    baseline = read(source)
    require(baseline["protocol"] == "H129" and not baseline["history_only"], "complete H129 required")
    for tag in ("H120", "H124", "H128"):
        require(baseline["references"][tag]["manifest"] == journal.fingerprint(root.parent/tag/"train/meta.json"),
                "manifest mismatch")

    @lru_cache(maxsize=256)
    def gray(tag, key):
        data = np.frombuffer(pixels(root.parent/tag/"train", key), np.uint8).reshape(800, 1280, 3)
        return sensory_audit.features(data, SIDE)["gray"]

    samples = []
    for r in baseline["events"]:
        if "excluded" in r:
            continue
        tag = r["id"].split(".")[0]
        v = variants(gray(tag, r["after"]), gray(tag, r["before"]))
        require(sha256(v[1].astype("<f4").tobytes()).hexdigest() == r["rate_hash"], "unexpected input")
        samples.append((r, v))
    existing = {q["id"]: q["rates_any"] for q in baseline["queries"]}
    report = {}
    for div in DIVISORS:
        own = [(r, x[div]) for r, x in samples if r["own"]]
        past = [(r, v) for r, v in own if r["arm"] in ("shift", "fast")]
        demos = [(r, x[div]) for r, x in samples if not r["own"]]
        votes = predict(own, demos)
        require(len(votes) == len(existing) == 160, "missing demonstration")
        if div == 1:
            require(all(existing[v["id"]]["labels"] == v["labels"] and
                        existing[v["id"]]["distance"] == v["distance"] for v in votes), "nearest comparison")
        report[div] = dict(past=patterns(past), demos=patterns(demos), votes=votes, all=tally(votes),
                           by_key={k: tally([v for v in votes if v["target"] == k]) for k in TARGETS},
                           by_arm={k: tally([v for v in votes if v["arm"] == k]) for k in ARMS})
    return dict(protocol="H129", reference=journal.fingerprint(source), source=journal.fingerprint(Path(__file__)),
                divisors=report)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("exposure", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "new private output required")
    report = analyze(args.archive.resolve(), args.exposure.resolve())
    journal.store(args.output, report)
    for div, row in report["divisors"].items():
        print(div, row["past"]["unique"], row["past"]["ambiguous"], row["demos"]["unique"], row["all"])
