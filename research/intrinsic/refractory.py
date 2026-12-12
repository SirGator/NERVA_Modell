"""H113. Offline observer of the native Poisson and sensory-neuron outputs."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .change_budget import images, planes, MODES, SECONDS
from .terminal_audit import read

KEYS = ("lp", "pair2_appears", "pair6_appears", "pair6_cold")
COUNT = 2048


def simulate(proc, array, active, seed):
    def batch(idx, count):
        rates = [[int(i), float(array[i])] for i in idx]
        limit = min(count, 500_000//max(1, len(idx)))
        values = []
        for offset in range(0, count, limit):
            n = min(count-offset, limit)
            req = dict(seed=seed+offset, rates=rates, count=n)
            print(journal.compact(req), file=proc.stdin, flush=True)
            values.extend(json.loads(proc.stdout.readline()) for _ in range(n))
        return np.asarray(values, dtype=np.int64).reshape(count, len(idx), 2)

    # Full-frame evaluation on the first seed of each condition and side.
    # Preserve absolute channel IDs in the marginal calculation.
    full = batch(range(len(array)), 1)
    counts = batch(active, COUNT)
    require(np.array_equal(counts[0], full[0, active]), "channel marginal differs")
    return counts, full.sum(axis=1)[0].tolist()


def observe(proc, left, right, seed):
    active = np.flatnonzero(left != right)
    a, b = [v[active].astype(np.float64) for v in (left, right)]
    signs = np.sign(a-b).astype(np.int64)
    expected = []
    for r in (a, b):
        expected.append(SECONDS*np.column_stack((r, r/(1+.001*r))))
    mid = signs @ ((expected[0]+expected[1])/2)
    result = dict(seed=seed, changed=len(active), peak=float(max(left.max(), right.max())),
                  events=[SECONDS*float(x.sum(dtype=np.float64)) for x in (left, right)],
                  threshold=mid.tolist(), sides=[])
    for side, array in enumerate((left, right)):
        counts, full = simulate(proc, array, active, seed+side*COUNT)
        diff = ((1-2*side)*((signs @ counts)-mid))
        result["sides"].append(dict(full_first=full, wins=(diff > 0).sum(axis=0).tolist(),
                                    ties=(diff == 0).sum(axis=0).tolist(),
                                    mean=counts.sum(axis=1).mean(axis=0).tolist(),
                                    variance=counts.sum(axis=1).var(axis=0).tolist()))
    raw, signal = [sum(s["wins"][i]+.5*s["ties"][i] for s in result["sides"])/(2*COUNT)
                   for i in range(2)]
    result.update(raw=raw, signal=signal)
    return result


def compare(base, calibration, binary, output):
    setup = read(calibration)
    frames, probes, sizes, sha = images(base)
    require((setup["journal"], setup["sizes"], setup["seconds"]) == (sha, sizes, SECONDS),
            "different calibration archive")
    rows = []
    with subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        for n in (16, 64, 128):
            ids = {x for key in KEYS for x in probes[key] if x is not None}
            gray = {x: sensory_audit.features(frames[x], n)["gray"] for x in ids}
            grid = setup["grids"][str(n)]
            for name in KEYS:
                left, right, pa, pb = probes[name]
                data = [planes(gray[a], gray.get(b)) for a, b in ((left, pa), (right, pb))]
                for mode in (*MODES, "capped"):
                    reference = grid["both" if mode == "capped" else mode]
                    arrays = [np.concatenate([g*p for g, p in zip(reference["gain"], pair, strict=True)
                                              if g]).astype(np.float32) for pair in data]
                    require(np.allclose([SECONDS*x.sum(dtype=np.float64) for x in arrays],
                                        reference["probes"][name]["events"], rtol=1e-6), "wrong input rates")
                    if mode == "capped":
                        arrays = [np.minimum(v, np.float32(120)) for v in arrays]
                    seed = 113_000_000 + 2*COUNT*len(rows)
                    result = observe(proc, *arrays, seed)
                    if mode == "change" and name.endswith("_cold"):
                        require(result["changed"] == 0 and result["signal"] == .5, "unexpected cold response")
                    rows.append(dict(n=n, pair=name, mode=mode, **result))
                    print(n, name, mode, result["changed"], result["raw"], result["signal"], flush=True)
        proc.stdin.close()
        require(proc.wait() == 0 and len(rows) == 48, "incomplete probe")
    journal.store(output, dict(observations_per_side=COUNT, rows=rows, journal=sha,
                               binary=journal.fingerprint(binary), calibration=journal.fingerprint(calibration)))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "calibration", "binary", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve previous result")
    compare(args.base.resolve(), args.calibration, args.binary.resolve(), args.output)
