"""H129. Replay native and quarter-gain ON/OFF receptors on the same recorded images.

python -B -m intrinsic.binding_resample H128 PRIVATE/exposure.json PRIVATE/resample.json

The original history starts at H120 shift tick 48. Both streams continue through
H124 fast and fork from their own state for each H128 arm. The image sequence
is fixed even after counterfactual spikes differ. There is no core, motor or VM.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path
import resource

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .binding_cap import variants
from .binding_exposure import ARMS, Sample, evaluate
from .letter_optics import sensor
from .pool_check import CHANNELS, PIXELS, SEED, SIDE, TICKS, TICK_US, checkpoint, receptor
from .route_build import MAGIC
from .terminal_audit import read

DIVISORS = (1, 4)
WIDTH = CHANNELS-PIXELS


def saved(path, digest, tick):
    gray, streams, cells = checkpoint(path, digest, MAGIC["shift"].encode(), tick)
    return gray, streams[PIXELS:], cells[PIXELS:]


def advance(tick, state, hz):
    """Make a new state. Previous immutable tuples are shared safely across forks."""
    streams, cells = state
    trace = [Counter() for _ in range(len(hz)*TICKS)]
    next_streams, next_cells, raw = [], [], [0, 0]
    for i, series in enumerate(hz.T):
        stream, cell, count = receptor(PIXELS+i, tick*TICK_US, streams[i], cells[i], series.tolist(), trace)
        next_streams.append(stream)
        next_cells.append(cell)
        raw[i//PIXELS] += count
    counts = np.zeros((len(hz), WIDTH), dtype=np.int32)
    for j, events in enumerate(trace):
        for ch, n in events.items():
            counts[j//TICKS, ch-PIXELS] += n
    return (next_streams, next_cells), trace, counts, raw


def verify_original(rows, trace):
    checked = 0
    for row in rows:
        net = row["net"]
        require(len(net["bins"]) == len(net["visual_trace"]) == TICKS, "tick count")
        for b, logged in zip(net["bins"], net["visual_trace"], strict=True):
            events = trace[checked]
            require([[ch, n] for ch, n in events.items()] == [v for v in logged if v[0] >= PIXELS],
                    f"ON/OFF spike mismatch in row {row['i']}, tick {checked % TICKS}")
            totals = [0, 0]
            for ch, n in events.items():
                totals[ch//PIXELS-1] += n
            require(totals == b["planes"][1:], "plane mismatch")
            checked += 1
    require(checked == len(trace), "unattached spike ticks")


def segment(root, name, run, rows, prior, targets, samples, gray):
    tick = run["tick"]
    previous, state, digest, start = prior
    require((digest, start) == (run["before"], tick), "discontinuous receptor stream")
    hz = {d: np.empty((len(rows), WIDTH), np.float32) for d in DIVISORS}
    for j, row in enumerate(rows):
        t = tick+TICKS*j
        require((row["arm"], row["i"], row["net"]["start"], row["net"]["end"]) ==
                (run["arm"], run["first"]+j, t*TICK_US+1, (t+TICKS)*TICK_US), "branch or time mismatch")
        current = gray(name, row["image"], row["sensor"])
        change = variants(current, current if previous is None else previous)
        for d in DIVISORS:
            hz[d][j] = change[d]
        previous = current

    stop = tick+len(rows)*TICKS
    last, streams, cells = saved(root.parent/name/run["save"], run["after"], stop)
    require(np.array_equal(last, previous), "optical memory mismatch")
    following, totals = {}, {}
    for d in DIVISORS:
        following[d], trace, counts, raw = advance(tick, state[d], hz[d])
        if d == 1:
            verify_original(rows, trace)
            require(following[d] == (streams, cells), "original generator or receptor state mismatch")
        totals[d] = dict(raw=raw, accepted=counts.reshape(len(rows), 2, PIXELS).sum(axis=(0, 2)).tolist())
        for j, row in enumerate(rows):
            event = targets.get(f"{name}.{row['i']-1}")
            if event is None:
                continue
            require(j > 0 and event["arm"] == row["arm"] and event["episode"] == row["episode"]
                    and (event["before"], event["after"]) == (rows[j-1]["sensor"], row["sensor"]),
                    "H129 outcome pair mismatch")
            info = dict(event, hz=float(hz[d][j].sum(dtype=np.float64)), pulses=int(counts[j].sum()),
                        rate_hash=sha256(hz[d][j].astype("<f4").tobytes()).hexdigest(),
                        spike_hash=sha256(counts[j].astype("<i4").tobytes()).hexdigest())
            require(d != 1 or info == event, "H129 original vector mismatch")
            samples[d].append(Sample(info, hz[d][j].copy(), counts[j].copy()))
        del trace
    report = dict(archive=name, arm=run["arm"], part=run["part"], start=tick, stop=stop, counts=totals)
    print(name, run["arm"], run["part"], tick, stop, totals, flush=True)
    return (previous, following, run["after"], stop), report


def analyze(root, source):
    baseline = read(source)
    require(baseline["protocol"] == "H129" and not baseline["history_only"] and SEED == 71, "wrong source")
    targets = {v["id"]: v for v in baseline["events"] if "excluded" not in v}
    samples = {d: [] for d in DIVISORS}
    reports = []

    @lru_cache(maxsize=256)
    def gray(name, image, key):
        rgb = sensor(root.parent/name/"train", dict(image=image, sensor=key))
        return sensory_audit.features(rgb, SIDE)["gray"]

    for name, arms, size in (("H120", ("shift",), 64), ("H124", ("fast",), 64), ("H128", ARMS, 128)):
        archive = root.parent/name
        folder = archive/"train"
        ref = baseline["references"][name]
        meta = read(folder/"meta.json")
        require(meta.get("completed") and meta["protocol"] == name and meta["role"] == "train" and
                journal.fingerprint(folder/"meta.json") == ref["manifest"] and
                journal.fingerprint(folder/"journal.jsonl") == ref["journal"] == meta["hashes"]["journal.jsonl"],
                "training reference changed")
        runs = [r for r in meta["runs"] if r["arm"] in arms]
        require([(r["arm"], r["part"], r["count"]) for r in runs] ==
                [(arm, p, size) for arm in arms for p in (0, 1)], "branch layout")
        if name == "H120":
            first = runs[0]
            require(first["tick"] == 48 and first["old"] == "shift/start.nvm", "wrong H120 origin")
            image, streams, cells = saved(archive/first["old"], first["before"], 48)
            history = (image, {d: (streams, cells) for d in DIVISORS}, first["before"], 48)
        entries = iter(journal.entries(folder))
        for _ in range(runs[0]["first"]):
            next(entries)
        for run in runs:
            if run["part"] == 0:
                branch = history
            rows = [next(entries) for _ in range(size)]
            branch, report = segment(root, name, run, rows, branch, targets, samples, gray)
            reports.append(report)
            del rows
        if name != "H128":
            history = branch
    results = {}
    for d, events in samples.items():
        require(len(events) == len(targets) and {e.info["id"] for e in events} == set(targets), "H129 sample set")
        past = [s for s in events if s.info["arm"] in ("shift", "fast")]
        current = [s for s in events if s.info["arm"] in ARMS]
        stats = evaluate(past, current, [s.info for s in current])
        require(d != 1 or (stats["scores"], stats["queries"]) == (baseline["scores"], baseline["queries"]),
                "original classification mismatch")
        results[d] = stats
        print(d, [(k, v["hits"], v["wrong"], v["abstain"]) for k, v in stats["scores"]["all"].items()])
    return dict(protocol="H129", reference=journal.fingerprint(source), source=journal.fingerprint(Path(__file__)),
                seed=SEED, fixed_images=True, channels=WIDTH, plane_order=["ON", "OFF"], segments=reports,
                divisors=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "exposure", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.output.resolve()
    require(not dest.exists() and not any(dest.is_relative_to(root.parent/k) for k in ("H120", "H124", root.name)),
            "new private output required")
    cap = 3*2**30
    resource.setrlimit(resource.RLIMIT_AS, tuple(cap if x == resource.RLIM_INFINITY else min(cap, x)
                                               for x in resource.getrlimit(resource.RLIMIT_AS)))
    journal.store(dest, analyze(root, args.exposure.resolve()))
