"""Audit the post-cue interventions against their undisturbed branches."""

import json
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from sensory_organization.trials import digest, read, write

from .region_joint import ROOT, audit, discriminated

ARCHIVE = ROOT / "results/region-delay.json.gz"
SEEDS = range(32700, 32724)
PAUSES = ("same", "slow", "receiver", "remote")
CASES = tuple(product(SEEDS, (False, True), PAUSES))


def generate(binary, workers):
    def one(spec):
        seed, learn, mode = spec
        return json.loads(
            subprocess.check_output([binary, str(seed), "15", mode, str(learn).lower()])
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, CASES))


def compare(data, first, second, indices):
    x = data[first]
    y = data[second]
    diff = x - y
    intervals = np.quantile(diff[indices].mean(axis=1), [0.025, 0.975])
    return {
        "first": float(x.mean()),
        "second": float(y.mean()),
        "delta": float(diff.mean()),
        "interval": intervals.tolist(),
        "signs": [int((np.sign(diff) == s).sum()) for s in (1, 0, -1)],
    }


def voltage_readout(panel):
    """Exploratory: same paired cross-view test before any query spikes arrive."""
    volts = {}
    for t in panel:
        raw = t["voltage"]
        if len(raw) != 64 or any(type(n) != int or not 0 <= n < 2**32 for n in raw):
            raise ValueError("invalid voltage bits")
        vector = np.asarray(raw, dtype=np.uint32).view(np.float32).astype(np.float64)
        if not np.isfinite(vector).all():
            raise ValueError("nonfinite voltage")
        volts[t["gap_ms"], t["row"], t["right"]] = vector
    out = {}
    for gap in (16, 80):
        pairs = np.array([[volts[gap, row, right] for right in (False, True)] for row in (2, 1, 3)])
        out[f"rms_{gap}"] = float(np.sqrt(np.mean((pairs[:, 0] - pairs[:, 1]) ** 2)))
        for key, x in (("voltage", pairs), ("coarse", np.rint(pairs * 10))):
            out[f"{key}_{gap}"] = sum(discriminated(x[0], p) for p in x[1:]) / 2
    return out


def summarize(records):
    if [(r["seed"], r["learn"], r["pause"]) for r in records] != list(CASES):
        raise ValueError("unmatched delay study")
    sham = {}
    metrics = []
    for r in records:
        seed, learn, mode = r["seed"], r["learn"], r["pause"]
        if (
            r["arm"] != 15
            or type(learn) != bool
            or (not learn and r["changed"])
            or r["blocked"] != (192 if mode in ("remote", "receiver") else 0)
        ):
            raise ValueError("incorrect delay control")
        cues = [
            (t["row"], t["right"], t["gap_ms"], t["immediate"], t["copies"]) for t in r["trials"]
        ]
        if mode == "same":
            sham[seed, learn] = cues, r["changed"]
        if sham[seed, learn] != (cues, r["changed"]):
            raise ValueError("nonidentical pre-intervention observations")
        metrics.append(audit(r) | voltage_readout(r["trials"]))

    draws = np.random.default_rng(32700).integers(len(SEEDS), size=(100000, len(SEEDS)))
    result = {"digest": digest(records), "means": {}, "contrasts": {}}
    for key in metrics[0]:
        # First axis is learning (off/on), second is intervention. Never resample trials.
        data = np.array([v[key] for v in metrics]).reshape(len(SEEDS), 2, 4).transpose(1, 2, 0)
        result["means"][key] = data.mean(axis=2).tolist()
        if key.startswith(("context_", "motor_", "different_")):
            result["contrasts"][key] = {
                "slow": compare(data, (1, 1), (1, 0), draws),
                "slow_fixed": compare(data, (0, 1), (0, 0), draws),
                "local_vs_remote": compare(data, (1, 2), (1, 3), draws),
                "learning": compare(data, (1, 0), (0, 0), draws),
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
