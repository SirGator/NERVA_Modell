"""H114. Independently check archived optical memory, receptors and delivery.

python3 -B -m intrinsic.pool_check H114 train PRIVATE_REPORT.json
python3 -B -m intrinsic.pool_check H114 tests PRIVATE_REPORT.json

Linux, same libm as the recorded Rust process. Reads complete local runs only.
Each run starts at its saved sensory state. The reference generates no core
activity or actions. It checks delivered counts, not currents or target IDs.
"""
import argparse
from collections import Counter
from ctypes import CDLL, c_float
from functools import lru_cache
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import struct

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .letter_optics import sensor
from .rounding import GOLDEN, MASK, f32, mix64
from .terminal_audit import N, PORTS, SEED, TICKS, read

SIDE, PIXELS, CHANNELS = 64, 4096, 12_288
TICK_US = 10_000
WINDOW = TICKS * TICK_US
MAGIC = {"light": b"NV114B01", "dim": b"NV114D01", "mixed": b"NV114M01", "frozen": b"NV114M01"}
# H112, 64 x 64. One allocation over twelve images, no per-image normalisation.
BRIGHT, CHANGE = 0.06249011066696483, 63.54697897904241
expf = CDLL(None).expf
expf.argtypes, expf.restype = [c_float], c_float


def fanout():
    """Count anchors first. A channel reaches the 4x4 anchors ending there."""
    code = np.arange(N, dtype=np.uint64) + np.uint64(SEED*GOLDEN & MASK)
    code = mix64(code)
    result = []
    for p in range(3):
        x = 4*(code & 15) + ((code >> (24+4*p)) & 3)
        y = 4*((code >> 4) & 15) + ((code >> (26+4*p)) & 3)
        hist = np.bincount((SIDE*y+x).astype(int), minlength=PIXELS).reshape(SIDE, SIDE)
        totals = sum(np.roll(hist, (dy, dx), (0, 1)) for dy in range(4) for dx in range(4))
        require(totals.min() > 0 and totals.sum() == N*16, "contact coverage")
        result.append(totals.ravel())
    return np.array(result)


def rates(gray, previous, mode):
    diff = np.zeros_like(gray) if previous is None else gray-previous
    fields = np.stack((gray, np.maximum(diff, 0), np.maximum(-diff, 0)))
    b = BRIGHT if mode == "light" else BRIGHT/2
    d = CHANGE if mode in ("mixed", "frozen") else 0.
    # Native f32 projection, f64 gain, back to f32 before the H113 cap.
    scaled = ((fields*np.float32(120)).astype(np.float64) * np.array([b, d, d])[:, None]).astype(np.float32)
    return np.minimum(scaled, np.float32(120)), np.count_nonzero(scaled > 120, axis=1)


def receptor(ch, start, old, cell, series, trace):
    """One Poisson stream. Timestamps are rounded up, old rate wins at a switch.

    Threshold and amplitude are one, rest and reset zero. Only the 1 ms
    refractory interval can block an event. Every arrival updates both traces.
    """
    def draw():
        nonlocal rng
        rng = (rng+GOLDEN) & MASK
        return -math.log(((mix64(rng) >> 12)+.5)/(1 << 52))*1_000_000.

    def predict():
        if rate:
            at = anchor+math.ceil(max(0., remaining/rate))
            if at <= MASK:
                return at

    if old is None:
        rng = mix64(SEED ^ mix64(ch))
        anchor, remaining, rate, due = start+1, draw(), 0., None
    else:
        rng, anchor, remaining, rate, due = old
        require(due == predict() and (due is None or due > start), "invalid pending spike")
    updated, last, ready, count, activity, inputs = cell
    raw = 0
    for i, new in enumerate((*series, None)):
        if new == rate:
            continue
        until = start+i*WINDOW+int(new is not None)
        while due is not None and due <= until:
            raw += 1
            decay = expf(-f32(due-updated)/50_000.)
            activity = f32(activity*decay)
            inputs = f32(f32(inputs*decay)+1.)
            updated = due
            if due >= ready:
                slot = (due-start-1)//TICK_US
                trace[slot][ch] += 1
                last, ready, count = due, due+1000, count+1
                activity = f32(activity+1.)
            remaining -= (due-anchor)*rate
            remaining += draw()
            anchor = due
            due = predict()
        if new is not None:
            remaining -= (until-anchor)*rate
            anchor, rate = until, new
            due = predict()
    return (rng, anchor, remaining, rate, due), (updated, last, ready, count, activity, inputs), raw


def checkpoint(path, digest, magic, tick):
    require(journal.fingerprint(path) == digest, f"checkpoint hash {path.name}")
    with path.open("rb") as stream:
        tag, size = struct.unpack("<8sI", stream.read(12))
        require(tag == magic and size <= 32*2**20 and path.stat().st_size == 20+size+44*N,
                "checkpoint layout")
        h = json.loads(stream.read(size))
    poisson = h["poisson"]
    fresh = tick == 48
    require((h["n"], h["seed"], h["tick"], poisson["seed"], len(h["sensory"])) ==
            (N, SEED, tick, SEED, CHANNELS) and len(poisson["channels"]) == (0 if fresh else CHANNELS)
            and not poisson["pending"]["events"] and
            poisson["pending"]["completed_until"] == (None if fresh else tick*TICK_US),
            "sensory clock or channels")
    gray = np.asarray(h["prev_gray"], dtype=np.float32)
    require(gray.shape == ((0,) if fresh else (PIXELS,)) and np.all((0 <= gray) & (gray <= 1)),
            "optical memory shape or values")
    cells, streams = [], []
    for i, c in enumerate(h["sensory"]):
        p = c["params"]
        # Channel IDs are contiguous. Neuron IDs above 255 skip the H108
        # core, motor and copy cells, which retain their original identities.
        identity = i if i < 256 else i+N+2*len(PORTS)
        require((c["id"], c["threshold"], p["threshold"], p["resting_potential"], p["reset_potential"],
                 p["refractory_period_us"], p["activity_trace_tau_us"], c["membrane_potential"]) ==
                (identity, 1, 1, 0, 0, 1000, 50_000, 0) and
                not any(v for k, v in p["intrinsic"].items() if not k.endswith("_tau_us")) and
                not any(c[k] for k in ("intrinsic_current", "threshold_adaptation", "burst_drive",
                                       "adaptation_drive", "rebound_drive")) and
                c["modulation"]["threshold_shift"] == c["modulation"]["intrinsic_drive"] == 0,
                "receptor configuration")
        state = (c["last_update"], c["last_spike"], c["refractory_until"], c["spike_count"],
                 f32(c["activity_trace"]), f32(c["input_trace"]))
        require(not fresh or state == (0, None, 0, 0, 0., 0.), "nonempty new receptor")
        cells.append(state)
        if fresh:
            streams.append(None)
        else:
            s = poisson["channels"][str(i)]
            streams.append((s["rng"]["state"], s["anchor"], s["remaining"], s["rate_hz"], s["next_spike"]))
    return None if fresh else gray, streams, cells


def verify(rows, mode, tick, initial, final, fan, frames):
    gray, streams, cells = initial
    expected_gray, expected_streams, expected_cells = final
    start = tick*TICK_US
    series, clipped, observed = [], [], []
    for j, r in enumerate(rows):
        net = r["net"]
        require((net["start"], net["end"], len(net["bins"]), len(net["visual_trace"])) ==
                (start+j*WINDOW+1, start+(j+1)*WINDOW, TICKS, TICKS), "observation interval")
        current = frames(r["image"], r["sensor"])
        hz, cap = rates(current, gray, mode)
        series.append(hz)
        clipped.append(cap)
        gray = current
        observed.extend(zip(net["visual_trace"], net["bins"], strict=True))
    require(np.array_equal(gray, expected_gray), "wrong last optical memory")
    trace = [Counter() for _ in observed]
    raw = np.zeros(3, dtype=np.int64)
    hz = np.stack(series)
    for ch, history in enumerate(hz.reshape(len(rows), CHANNELS).T):
        stream, cell, n = receptor(ch, start, streams[ch], cells[ch], history.tolist(), trace)
        require(stream == expected_streams[ch], f"final Poisson state at channel {ch}")
        require(cell == expected_cells[ch], f"final sensory state at channel {ch}")
        raw[ch//PIXELS] += n
    counts = np.zeros((len(rows), 2, 3), dtype=np.int64)
    multiplicity = fan.ravel().tolist()
    for j, (events, (logged, b)) in enumerate(zip(trace, observed, strict=True)):
        require(logged == [[ch, n] for ch, n in events.items()], f"channel pulses at tick {tick+j+1}")
        planes, delivered = [0]*3, [0]*3
        for ch, n in events.items():
            planes[ch//PIXELS] += n
            delivered[ch//PIXELS] += n*multiplicity[ch]
        require((b["planes"], b["fan"], b["visual"], b["visual_arrivals"]) ==
                (planes, delivered, sum(planes), sum(delivered)), f"delivery at tick {tick+j+1}")
        counts[j//TICKS] += (planes, delivered)
    planes, delivered = counts.sum(axis=0)
    return dict(raw=raw.tolist(), planes=planes.tolist(), fan=delivered.tolist(),
                rejected=(raw-planes).tolist(), capped=np.sum(clipped, axis=0).tolist(),
                peak_hz=hz.max(axis=(0, 2)).tolist(), windows=counts.tolist())


def check(root, phase):
    folder = root/phase
    meta = read(folder/"meta.json")
    digest = journal.fingerprint(folder/"journal.jsonl")
    require(meta.get("completed") and (meta["protocol"], meta["role"]) == ("H114", phase)
            and meta["hashes"]["journal.jsonl"] == digest, "incomplete or changed journal")
    fan = fanout()
    entries = iter(journal.entries(folder))
    count = 64 if phase == "train" else 9
    arms = list(MAGIC) if phase == "train" else ["light0", "dim0", "mixed0", *MAGIC]
    expected = {(arm, p) for arm in arms for p in range(2 if phase == "train" else 6)}

    @lru_cache(maxsize=512)
    def frames(image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        return sensory_audit.features(rgb, SIDE)["gray"]

    get_start = lru_cache(maxsize=1)(checkpoint)
    reports = []
    for run in meta["runs"]:
        arm, tick = run["arm"], run["tick"]
        mode = arm.removesuffix("0")
        expected.remove((arm, run["part"]))
        require(run["count"] == count and run["first"] == count*len(reports), "window count")
        rows = [next(entries) for _ in range(count)]
        require(all(r["arm"] == arm for r in rows), "arm mismatch")
        initial = get_start(root/run["old"], run["before"], MAGIC[mode], tick)
        final = checkpoint(root/run["save"], run["after"], MAGIC[mode], tick+TICKS*count)
        result = verify(rows, mode, tick, initial, final, fan, frames)
        reports.append(dict(arm=arm, part=run["part"], first=run["first"], tick=tick,
                            before=run["before"], after=run["after"], **result))
        print(arm, run["part"], result["planes"], result["fan"], flush=True)
    require(not expected and next(entries, None) is None, "missing or extra run")
    return dict(protocol="H114", role=phase, journal=digest, windows=len(reports)*count,
                manifest=journal.fingerprint(folder/"meta.json"), channels=CHANNELS,
                plane_order=["brightness", "on", "off"], window_order=["planes", "fan"],
                fanout_min=fan.min(axis=1).tolist(), fanout_max=fan.max(axis=1).tolist(),
                fanout_sha256=sha256(fan.astype("<u4").tobytes()).hexdigest(), runs=reports)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive and prior output")
    report = check(args.archive.resolve(), args.phase)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
