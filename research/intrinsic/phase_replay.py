"""H130. Compare deterministic and Poisson ON/OFF encoding on fixed training images.

The independent reference also supports a receptor with prior H128 history.
Use microseconds and the exact binary32 inputs emitted by the visual adapter.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import resource
import struct
import subprocess

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .binding_cap import variants
from .binding_exposure import ARMS, Sample, evaluate
from .letter_optics import sensor
from .pool_check import CHANNELS, PIXELS, SIDE, TICKS, TICK_US, WINDOW, expf
from .rounding import MASK, f32
from .terminal_audit import read

WIDTH = CHANNELS-PIXELS
START = 48*TICK_US
FRESH = (0, None, 0, 0, 0., 0.)


def receptor(ch, start, old, cell, series, trace, events=None):
    """Return (phase state, receptor cell, raw count), updating the accepted trace.

    start is the last completed time in us. A new channel starts at start+1.
    old is None or (anchor, phase, rate_hz, emitted, next_spike), in the native
    phase units of Hz times microseconds. A fresh encoder preserves cell state.
    trace contains a Counter per 10-ms tick. Optional events collect the raw
    crossings as (timestamp_us, channel, accepted) including refractory losses.
    """
    def predict(after):
        if rate and after < MASK:
            dt = ((float(emitted)+1.)*1e6-phase)/rate
            if dt < float(MASK):
                due = anchor+max(0, math.ceil(dt))
                if due <= MASK:
                    return max(due, after+1)

    if old is None:
        anchor, phase, rate, emitted, due = start+1, 0., 0., 0, None
    else:
        anchor, phase, rate, emitted, due = old
        require(anchor <= start and 0 <= phase <= 1e6 and 0 <= rate <= 1e6 and
                (due is None or due > start), "invalid rate state")
    updated, last, ready, count, activity, inputs = cell
    raw = 0
    for i, sample in enumerate((*series, None)):
        new = None if sample is None else f32(sample)
        if new == rate:
            continue
        until = start+i*WINDOW+int(new is not None)
        # A crossing exactly at a switch still belongs to the old rate.
        while due is not None and due <= until:
            raw += 1
            decay = expf(-f32(due-updated)/50_000.)
            activity = f32(activity*decay)
            inputs = f32(f32(inputs*decay)+1.)
            updated = due
            accepted = due >= ready
            if events is not None:
                events.append((due, ch, accepted))
            if accepted:
                trace[(due-start-1)//TICK_US][ch] += 1
                last, ready, count = due, due+1000, count+1
                activity = f32(activity+1.)
            emitted += 1
            due = predict(due)
        if new is not None:
            require(0 <= new <= 1e6, "invalid rate")
            phase = min(1e6, max(0., phase+(until-anchor)*rate-float(emitted)*1e6))
            anchor, rate, emitted = until, new, 0
            due = predict(until)
    return (anchor, phase, rate, emitted, due), (updated, last, ready, count, activity, inputs), raw


def verify(start, state, rates, native):
    """Verify every raw crossing, refractory decision and registered 10-ms count."""
    ticks = len(rates)*TICKS
    phase = native["phase"]
    require(len(native["ticks"]) == ticks and len(native["cells"]) == len(phase["channels"]) == WIDTH and
            phase["pending"] == dict(completed_until=start+ticks*TICK_US, events=[]), "state dimensions or clock")
    trace = [Counter() for _ in range(ticks)]
    events, next_state = [], []
    for i, series in enumerate(rates.T):
        ch = PIXELS+i
        old, cell = state[i]
        stream, new, _ = receptor(ch, start, old, cell, series.tolist(), trace, events)
        p = phase["channels"][str(ch)]
        require(stream == (p["anchor"], p["phase"], p["rate_hz"], p["emitted"], p["next_spike"]),
                f"phase mismatch at {ch}")
        observed = native["cells"][i]
        require(new == (*observed[:4], f32(observed[4]), f32(observed[5])), f"cell mismatch at {ch}")
        next_state.append((stream, new))
    events.sort()
    counts = np.zeros((len(rates), WIDTH), dtype=np.int32)
    last = 0
    for j, received in enumerate(native["ticks"]):
        at = start+j*TICK_US
        observed = Counter()
        for t, ch, fired in received:
            require(at < t <= at+TICK_US and last < len(events) and events[last] == (t, ch, fired),
                    f"crossing or refractory mismatch at {at}")
            last += 1
            if fired:
                counts[j//TICKS, ch-PIXELS] += 1
                observed[ch] += 1
        require(observed == trace[j], f"pulse counts at {at}")
    require(last == len(events), "missing native crossings")
    totals = counts.reshape(len(rates), 2, PIXELS).sum(axis=(0, 2)).tolist()
    return next_state, counts, dict(start_us=start, ticks=ticks, raw=last, accepted=totals, rejected=last-sum(totals))


def input_rates(root, baseline):
    """Read each unique recorded history once, including all non-query frames."""
    @lru_cache(maxsize=256)
    def gray(folder, image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        return sensory_audit.features(rgb, SIDE)["gray"]

    outcome = {v["id"]: v for v in baseline["events"] if "excluded" not in v}
    pairs = []
    hz = {d: np.empty((1280, WIDTH), dtype="<f4") for d in (1, 4)}
    j, previous, prior, time = 0, None, None, START
    for name, arms, size in (("H120", ("shift",), 64), ("H124", ("fast",), 64), ("H128", ARMS, 128)):
        folder = root.parent/name/"train"
        ref = baseline["references"][name]
        meta = read(folder/"meta.json")
        require(meta.get("completed") and meta["protocol"] == name and meta["role"] == "train" and
                journal.fingerprint(folder/"meta.json") == ref["manifest"] and
                journal.fingerprint(folder/"journal.jsonl") == ref["journal"] == meta["hashes"]["journal.jsonl"],
                "training archive mismatch")
        runs = [r for r in meta["runs"] if r["arm"] in arms]
        require([(r["arm"], r["part"], r["count"]) for r in runs] ==
                [(arm, p, size) for arm in arms for p in (0, 1)], "branch layout")
        entries = iter(journal.entries(folder))
        for _ in range(runs[0]["first"]):
            next(entries)
        fork = previous, prior, time
        for run in runs:
            if run["part"] == 0:
                previous, prior, time = fork
            require(run["tick"]*TICK_US == time and (run["before"] == prior if prior else
                    run["old"] == "shift/start.nvm"), "start checkpoint")
            for k in range(size):
                r = next(entries)
                require((r["i"], r["arm"], r["net"]["start"], r["net"]["end"]) ==
                        (run["first"]+k, run["arm"], time+1, time+WINDOW), "clock or branch")
                now = gray(folder, r["image"], r["sensor"])
                changes = variants(now, now if previous is None else previous)
                for d in hz:
                    hz[d][j] = changes[d]
                event = outcome.get(f"{name}.{r['i']-1}")
                if event is not None:
                    require(k > 0 and event["after"] == r["sensor"] and event["before"] == before and
                            sha256(hz[1][j].tobytes()).hexdigest() == event["rate_hash"], "query change")
                pairs.append(event)
                j, previous, before, time = j+1, now, r["sensor"], time+WINDOW
            prior = run["after"]
    require(j == 1280 and {v["id"] for v in pairs if v} == set(outcome), "missing sample")
    return hz, pairs


def classify(binary, rates, pairs):
    plan = struct.pack("<III", 256, 256, 4)
    outputs = subprocess.check_output([binary], input=plan+rates.tobytes()).splitlines()
    require(len(outputs) == 5, "native block count")
    history, samples, reports = [(None, FRESH)]*WIDTH, [], []
    for i, encoded in enumerate(outputs):
        offset = 256*i
        start = START+(256*WINDOW if i else 0)
        state, counts, report = verify(start, history, rates[offset:offset+256], json.loads(encoded))
        if i == 0:
            history = state
        reports.append(dict(branch=ARMS[i-1] if i else "shared", **report))
        for j, vector in enumerate(counts, offset):
            event = pairs[j]
            if event is not None:
                info = dict(event, hz=float(rates[j].sum(dtype=np.float64)), pulses=int(vector.sum()),
                            rate_hash=sha256(rates[j].tobytes()).hexdigest(),
                            spike_hash=sha256(vector.astype("<i4").tobytes()).hexdigest())
                samples.append(Sample(info, rates[j], vector.copy()))
    past = [s for s in samples if s.info["arm"] in ("shift", "fast")]
    current = [s for s in samples if s.info["arm"] in ARMS]
    return dict(blocks=reports, **evaluate(past, current, [s.info for s in current]))


def audit(root, binary, exposure, poisson):
    baseline, ref = read(exposure), read(poisson)
    require(baseline["protocol"] == ref["protocol"] == "H129" and not baseline["history_only"] and
            ref["reference"] == journal.fingerprint(exposure) and ref["seed"] == 71 and ref["fixed_images"],
            "wrong H129 references")
    hz, pairs = input_rates(root, baseline)
    results, effects = {}, {}
    for d, rates in hz.items():
        result = classify(binary, rates, pairs)
        original = ref["divisors"][str(d)]
        require(len(result["queries"]) == len(original["queries"]) == 160, "query count")
        transitions = Counter()
        for x, y in zip(original["queries"], result["queries"], strict=True):
            require(all(x[k] == y[k] for k in ("id", "target", "arm", "column", "half", "rates_any", "rates_column")),
                    "changed H129 rates, assignment or eligibility")
            a, b = [v["spikes_any"]["prediction"] == v["target"] for v in (x, y)]
            transitions["retained" if a and b else "lost" if a else "gained" if b else "neither"] += 1
        a, b = [v["scores"]["all"]["spikes_any"]["hits"] for v in (original, result)]
        effects[d] = dict(poisson=a, deterministic=b, difference=b-a, transitions=dict(transitions))
        results[d] = result
        print(d, effects[d], flush=True)
    return dict(protocol="H130", source=journal.fingerprint(Path(__file__)), binary=journal.fingerprint(binary),
                rust=journal.fingerprint(Path(__file__).parents[1]/"examples/receptor_phase.rs"),
                exposure=journal.fingerprint(exposure), poisson=journal.fingerprint(poisson), fixed_images=True,
                divisors=results, effects=effects, interaction=effects[4]["difference"]-effects[1]["difference"])


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "binary", "exposure", "poisson", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.output.resolve()
    require(not dest.exists() and not any(dest.is_relative_to(root.parent/k) for k in ("H120", "H124", root.name)),
            "new private output required")
    resource.setrlimit(resource.RLIMIT_AS, tuple(3*2**30 if x == resource.RLIM_INFINITY else min(3*2**30, x)
                                               for x in resource.getrlimit(resource.RLIMIT_AS)))
    journal.store(dest, audit(root, args.binary.resolve(), args.exposure.resolve(), args.poisson.resolve()))
