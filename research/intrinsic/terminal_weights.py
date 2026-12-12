"""Read-only H105 checkpoint and training-journal analysis. No replay.

python3 -B -m intrinsic.terminal_weights H105 > weights.json
With --checkpoints-only, read sealed checkpoints from a manifest prefix
without opening the training journal or any files of unfinished runs.
"""
import argparse
import json
import math
from pathlib import Path
import struct

import numpy as np

from observatory import journal
from .audit import require

N = 1_000_000
ARMS = ("free", "watch", "fixed")
TICKS, WINDOWS, EPISODE = 32, 96, 16
EDGE = 0.00012
CELL = np.dtype(dict(names=["w"], formats=[("<f4", 4)], offsets=[24], itemsize=44))


def inhibitory(n):
    """Source order from hundred/affine.rs, pre-synaptic sign from hundred.rs."""
    i = np.arange(n, dtype=np.int64)
    inverse = pow(11, -1, n)
    sources = ((i-1) % n, (i+1) % n, (inverse*(i-2)) % n, (11*i+2) % n)
    mask = np.column_stack([src % 5 == 0 for src in sources])
    require(mask.sum() == 4*n//5, "unexpected source partition")
    return mask


def weights(path, digest, tick, n=N):
    require(journal.fingerprint(path) == digest, "checkpoint digest")
    with path.open("rb") as f:
        magic, size = struct.unpack("<8sI", f.read(12))
        require(magic == b"NV105K01" and size <= 16 << 20 and
                path.stat().st_size == 20 + size + CELL.itemsize*n, "checkpoint layout")
        header = json.loads(f.read(size))
        require((header["n"], header["seed"], header["tick"]) == (n, 71, tick), "checkpoint identity")
        w = np.fromfile(f, dtype=CELL, count=n)["w"].copy()
    require(w.shape == (n, 4) and np.all((0 <= w) & (w <= 2)), "invalid weight")
    return w


def count(mask):
    return int(np.count_nonzero(mask))


def distribution(x):
    values = x.astype(np.float64)
    q = np.quantile(values, [0, .01, .05, .50, .95, .99, 1]).tolist()
    return dict(count=x.size, mean=float(values.mean()), sd=float(values.std()),
                quantiles=dict(zip(("min", "p01", "p05", "p50", "p95", "p99", "max"), q)),
                zero=count(values == 0), two=count(values == 2),
                near_zero=count(values <= EDGE), near_two=count(values >= 2-EDGE))


def changes(x, y):
    delta = y.astype(np.float64)-x
    up, down = count(delta > 0), count(delta < 0)
    absolute = np.abs(delta)
    return dict(up=up, down=down, fraction=(up+down)/x.size, signed=float(delta.sum()),
                l1=float(absolute.sum()), mean_absolute=float(absolute.mean()), largest=float(absolute.max()))


def activity(bins):
    up = sum(t["increase"] for t in bins)
    down = sum(t["decrease"] for t in bins)
    movement = math.fsum(t["movement"] for t in bins)
    return dict(up=up, down=down, movement=movement, updates_per_exc=(up+down)/(4*N*4//5),
                ticks_with_change=sum(t["movement"] > 0 for t in bins))


def interval(rows, entry, pending):
    """Read precisely one sealed segment and verify its order and clocks."""
    bins = []
    for offset in range(WINDOWS):
        row = json.loads(next(rows))
        arm, i = entry["arm"], entry["first"]+offset
        episode, slot = divmod(i % 192, EPISODE)
        role = "observe" if arm != "free" and slot < 6 else "own"
        require((row["i"], row["arm"], row["trial"], row["episode"], row["slot"], row["task"], row["role"])
                == (i, arm, i//EPISODE, episode, slot, (0, 1, 1, 0)[episode % 4], role), "window order")
        net = row["net"]
        tick = entry["tick"] + offset*TICKS
        require(net["start"] == tick*10000+1 and net["end"] == (tick+TICKS)*10000 and
                len(net["bins"]) == TICKS and row["executed"] == pending and
                row["sent"] == (net["keys"] if role == "own" else []), "clock or history")
        pending = row["sent"]
        for t in net["bins"]:
            require(0 <= t["increase"] <= 3_200_000 and 0 <= t["decrease"] <= 3_200_000 and
                    math.isfinite(t["movement"]) and t["movement"] >= 0 and
                    (t["movement"] == 0) == (t["increase"] + t["decrease"] == 0), "update count")
            bins.append(t)
    require(pending == entry["pending"], "wrong final echo")
    stride = EPISODE*TICKS
    return dict(total=activity(bins), last_tick=activity(bins[-1:]),
                episodes=[activity(bins[j:j+stride]) for j in range(0, len(bins), stride)])


def analyse(root, study, meta, rows):
    mask = inhibitory(N)
    groups = {"exc": ~mask, "inh": mask}
    initial = weights(root/"start.nvm", study["artifacts"]["start.nvm"], 48)
    result = dict(study=meta["study"], start_sha256=study["artifacts"]["start.nvm"],
                  edge=EDGE, checkpoints_only=rows is None,
                  start={k: distribution(initial[g]) for k, g in groups.items()}, segments=[])
    runs = meta["runs"]
    require(len(runs) <= 6 and (rows is None or len(runs) == 6), "wrong segment count")
    for j, entry in enumerate(runs):
        arm, part = ARMS[j//2], j % 2
        if not part:
            previous, pending = initial, []
            old, before = "start.nvm", study["artifacts"]["start.nvm"]
        first, tick = j*WINDOWS, 48+part*WINDOWS*TICKS
        binary = "fixed" if arm == "fixed" else "keys"
        path = f"train/states/{arm}-{part}.nvm"
        require((entry["arm"], entry["part"], entry["first"], entry["count"], entry["tick"],
                 entry["old"], entry["before"], entry["save"], entry["binary"], entry["previous"])
                == (arm, part, first, WINDOWS, tick, old, before, path, binary, pending), "checkpoint chain")
        end = tick + TICKS*WINDOWS
        current = weights(root/path, entry["after"], end)
        locked = np.ones_like(mask) if arm == "fixed" else mask
        require(np.array_equal(current.view("<u4")[locked], initial.view("<u4")[locked]),
                "inhibitory or frozen weight changed")
        segment = dict(arm=arm, part=part, tick=end, checkpoint=entry["after"])
        for name, g in groups.items():
            x, y = previous[g], current[g]
            segment[name] = dict(weights=distribution(y), delta=changes(x, y))
        if part:
            a, b, d = (w[~mask] for w in (initial, previous, current))
            both = (b != a) & (d != b)
            segment["across_halves"] = dict(both=count(both), reversed=count(both & ((b > a) != (d > b))),
                                             start_to_end=changes(a, d))
        if rows is not None:
            segment["events"] = interval(rows, entry, pending)
            e, delta = segment["events"]["total"], segment["exc"]["delta"]
            require(e["movement"] + 1e-8 >= delta["l1"] and e["up"] >= delta["up"] and
                    e["down"] >= delta["down"] and (arm != "fixed" or e["movement"] == 0),
                    "journal inconsistent with checkpoint")
        result["segments"].append(segment)
        previous, pending, old, before = current, entry["pending"], path, entry["after"]
    return result


def run(root, checkpoints_only=False):
    study = json.loads((root/"study.json").read_text())
    meta = json.loads((root/"train/meta.json").read_text())
    require(study["study"] == meta["protocol"] == "H105" and study["magic"] == "NV105K01" and
            study["dims"]["cell"] == 44 and meta["role"] == "train" and
            meta["study"] == journal.fingerprint(root/"study.json"), "not an H105 training archive")
    if checkpoints_only:
        return analyse(root, study, meta, None)
    require(meta.get("completed"), "wait for completed training")
    log = root/"train/journal.jsonl"
    require(journal.fingerprint(log) == meta["hashes"]["journal.jsonl"], "journal digest")
    with log.open() as rows:
        result = analyse(root, study, meta, rows)
        require(next(rows, None) is None, "additional windows")
    result["journal"] = meta["hashes"]["journal.jsonl"]
    result["manifest"] = journal.fingerprint(root/"train/meta.json")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--checkpoints-only", action="store_true", help="skip journal, accept completed segments")
    args = cli.parse_args()
    print(json.dumps(run(args.archive, args.checkpoints_only), indent=2, allow_nan=False))
