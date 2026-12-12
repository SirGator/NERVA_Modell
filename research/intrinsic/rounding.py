"""I01 offline sensitivity to position-dependent rounding in the visual input.

Reconstruct the native Poisson encoder and sensory neurons only. The control
replaces the illuminated-minus-dark rate pattern by its eight-position mean.
Hold each recorded history fixed. There is no counterfactual motor simulation.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import islice, product
import json
import math
from pathlib import Path
import struct

import numpy as np

from .audit import decode, require, unpack
from .run import plan, settings, STEPS


WINDOW = 50_000
MASK = (1 << 64)-1
GOLDEN = 0x9E3779B97F4A7C15
# A, then D. Each follows the board's clockwise numbering. A tile affects
# four rows of three sensor cells, including two partially covered columns.
TILES = np.array([np.arange(256).reshape(16, 16)[y:y+4, x:x+3]
                  for offset in (2, 8) for x, y in ((offset, 4), (offset+3, 4),
                                                    (offset+3, 8), (offset, 8))])


def inputs(folder):
    gray, exact, positions = {}, {}, {}
    for file in sorted((folder/"frames").glob("*.png")):
        pos, rgb, g = decode(file)
        require(sha256(b"1280,800:"+rgb.tobytes()).hexdigest() == file.stem, "frame checksum")
        # Same coefficients as vision_encoder.rs, but integer sums before
        # dividing by 255 * 10000 * 4000, to check the exact optical contrast.
        luminance = rgb.astype(np.int32) @ np.array([2126, 7152, 722], np.int32)
        exact[file.stem] = luminance.reshape(16, 50, 16, 80).sum(axis=(1, 3)).ravel()
        gray[file.stem] = g.ravel()
        positions[file.stem] = pos
    require(len(gray) == 16 and set(positions.values()) == set(product(range(4), repeat=2)),
            "need the 16 I01 screens")
    raw = np.stack(list(exact.values()))
    spread = np.ptp(raw, axis=0)
    require(np.ptp(raw.sum(axis=1)) == 0 and np.all(np.ptp(spread[TILES], axis=0) == 0)
            and np.all(spread[TILES] > 0),
            "different exact tile contrasts")

    native = {k: (v.astype(np.float32)*np.float32(120)).astype(np.float64) for k, v in gray.items()}
    rates = np.stack(list(native.values()))
    background = rates.min(axis=0)
    delta = np.ptp(rates, axis=0)[TILES]
    template = delta.mean(axis=0)
    control = {}
    for key, (a, d) in positions.items():
        ids = TILES[[a, 4+d]]
        expected = np.zeros(256, dtype=bool)
        expected[ids] = True
        require(np.array_equal(native[key], np.where(expected, rates.max(axis=0), background))
                and np.array_equal(exact[key], np.where(expected, raw.max(axis=0), raw.min(axis=0))),
                "unexpected rate or receptor outside a light")
        # The Rust transducer widens rates to f64. Apply the control at that
        # boundary so a second f32 rounding cannot reintroduce a position cue.
        control[key] = background.copy()
        control[key][ids] += template
        require(np.all(control[key][ids]-background[ids] == template), "inexact template")
    sites = [dict(key="ad"[i//4], position=i % 4, changed_ids=tile[delta[i] != template].tolist(),
                  delta_hz=float(delta[i].sum()), max_correction_hz=float(abs(delta[i]-template).max()))
             for i, tile in enumerate(TILES)]
    board = dict(exact_luminance_span=0, gray_sum_span=float(np.ptp([g.sum() for g in gray.values()])), sites=sites,
                 variable_channels=int(np.count_nonzero(spread)), template_hz=template.tolist(),
                 max_correction_hz=float(abs(delta-template).max()),
                 changed_ids=sorted(TILES[delta != template].tolist()))
    return native, control, board


def mix64(v):
    v = ((v ^ (v >> 30))*0xBF58476D1CE4E5B9) & MASK
    v = ((v ^ (v >> 27))*0x94D049BB133111EB) & MASK
    return v ^ (v >> 31)


def poisson(seed, channel, rates):
    """NERVA/src/transduction/poisson.rs. Old rate wins at a change boundary."""
    state = mix64(seed ^ mix64(channel))

    def draw():
        nonlocal state
        state = (state+GOLDEN) & MASK
        return -math.log(((mix64(state) >> 12)+.5)/(1 << 52))*1_000_000.

    anchor, remaining, previous = 1, draw(), 0.
    spikes = []
    for i, rate in enumerate(rates):
        start = i*WINDOW+1
        if rate != previous:
            remaining -= (start-anchor)*previous
            anchor, previous = start, rate
        end = min(start+WINDOW, len(rates)*WINDOW)
        while rate:
            at = anchor+math.ceil(max(0., remaining/rate))
            if at > end:
                break
            spikes.append(at)
            remaining -= (at-anchor)*rate
            remaining += draw()
            anchor = at
    return spikes


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


@lru_cache(maxsize=250_000)
def decay(dt, tau):
    return f32(math.exp(f32(-dt/tau)))


def sensor(channel, root, stop, plastic):
    """I01 sensor cells only. Validate every native output against the journal."""
    arrivals = Counter(t+1 for t in root if t < stop)
    # simulation.rs staggers per-cell maintenance. Update after coincident inputs.
    first = mix64(channel+GOLDEN) % 100_000+1
    maintenance = range(first, stop+1, 100_000) if plastic else ()
    current = activity = inputs = voltage = 0.
    last = previous = ready = 0
    spikes = []
    for t in sorted(set(arrivals).union(maintenance)):
        equilibrium = f32(current*f32(.02))
        voltage = f32(equilibrium+f32(f32(voltage-equilibrium)*decay(t-last, 20_000)))
        scale = decay(t-last, 50_000)
        activity, inputs = f32(activity*scale), f32(inputs*scale)
        if t in arrivals:
            pulse = f32(arrivals[t]*f32(1.05))
            inputs = f32(inputs+pulse)
            if t >= ready:
                voltage = f32(voltage+pulse)
                if voltage >= 1.:
                    spikes.append(t)
                    ready, activity, voltage = t+1000, f32(activity+1.), 0.
        if t in maintenance:
            error = f32(f32(activity*20.)-8.)
            missing = f32(50.-f32(inputs*20.))
            gate = max(0., min(1., error))
            change = error if missing <= 0 else f32(max(0., error)+f32(missing*gate))
            step = f32(f32(.5*change)*f32((t-previous)/1_000_000))
            current = max(-10., min(20., f32(current-step)))
            previous = t
        last = t
    return spikes


def comparison(actual, alternate, root=False):
    """Compare timestamp multisets, with channel identity and multiplicity."""
    changed = {}
    counts, windows = {}, {}
    removed = added = max_shift = 0
    for ch, (a, b) in enumerate(zip(actual, alternate, strict=True)):
        if a == b:
            continue
        lost, gained = Counter(a)-Counter(b), Counter(b)-Counter(a)
        changed[ch] = min(lost.keys() | gained.keys())
        removed += lost.total()
        added += gained.total()
        if len(a) != len(b):
            counts[ch] = len(b)-len(a)
        x, y = [Counter((t-1)//WINDOW for t in train) for train in (a, b)]
        differences = {i: y[i]-x[i] for i in sorted(x.keys() | y.keys()) if x[i] != y[i]}
        if differences:
            windows[ch] = differences
        if root:
            # At the root, draw k has the same hazard in both trains. Matching
            # by ordinal no longer holds after membrane filtering and reset.
            max_shift = max([max_shift]+[abs(t-u) for t, u in zip(a, b)])
    result = dict(native_spikes=sum(map(len, actual)), template_spikes=sum(map(len, alternate)),
                  different_ids=list(changed), count_changed_channels=len(counts),
                  count_changed_channel_windows=sum(map(len, windows.values())),
                  channel_count_delta=counts, channel_slot_delta=windows,
                  native_only=removed, template_only=added,
                  first_us=min(changed.values(), default=None),
                  first_channel=min(changed, key=changed.get, default=None))
    if root:
        result["max_shift_us"] = max_shift
    return result


def trial(folder, rows, native, control):
    first = rows[0]
    j, arm, seed, cells, cycle = (first[k] for k in ("trial", "arm", "seed", "cells", "cycle"))
    cfg = unpack(folder/"states"/f"{j}.json.gz")["config"]
    require(cfg == settings(arm, seed, cells) and cfg["resolution"] == 16
            and cfg["coding"] == "poisson" and not cfg["rgb"], "wrong sensor configuration")
    observed = [[] for _ in range(256)]
    for slot, r in enumerate(rows):
        net = unpack(folder/"net"/f"{r['i']}.json.gz")
        require(net["omitted"] == 0 and len(net["events"]) == net["spikes"] and
                (net["start"], net["end"]) == (slot*WINDOW+1, (slot+1)*WINDOW), "incomplete spike log")
        for t, channel in net["events"]:
            if 0 <= channel < 256:
                observed[channel].append(t)
    rates = [np.stack([table[r["image"]] for r in rows]).T.tolist() for table in (native, control)]
    roots, sensors = [[], []], [[], []]
    for ch, (x, y) in enumerate(zip(*rates, strict=True)):
        for branch, values in enumerate((x, y)):
            if branch and x == y:
                roots[1].append(roots[0][-1])
                sensors[1].append(sensors[0][-1])
                continue
            events = poisson(seed, ch, values)
            fired = sensor(ch, events, len(rows)*WINDOW, cfg["plastic"])
            if not branch:
                require(fired == observed[ch], f"sensor replay differs at trial {j}, channel {ch}")
            roots[branch].append(events)
            sensors[branch].append(fired)
    return dict(trial=j, arm=arm, seed=seed, cells=cells, cycle=cycle,
                root=comparison(*roots, root=True), sensor=comparison(*sensors))


def total(runs, kind):
    items = [r[kind] for r in runs]
    result = {k: sum(item[k] for item in items) for k in
              ("native_spikes", "template_spikes", "native_only", "template_only",
               "count_changed_channels", "count_changed_channel_windows")}
    result["different_ids"] = sorted({ch for item in items for ch in item["different_ids"]})
    result["different_trials"] = sum(bool(item["different_ids"]) for item in items)
    if kind == "root":
        result["max_shift_us"] = max(item["max_shift_us"] for item in items)
    return result


def audit(folder, prefix=None):
    meta = json.loads((folder/"meta.json").read_text())
    schedule = plan()
    require(meta["protocol"] == "I01" and meta["plan"] == list(map(list, schedule))
            and meta["steps"] == STEPS == 64, "unexpected experiment")
    path = folder/"journal.jsonl"
    if prefix is None:
        raw = path.read_bytes()
        require(meta.get("completed") and sha256(raw).hexdigest() == meta["hashes"]["journal.jsonl"],
                "incomplete or changed journal")
    else:
        require(0 < prefix <= len(schedule), "invalid number of completed trials")
        with path.open("rb") as stream:
            raw = b"".join(islice(stream, prefix*STEPS))
        schedule = schedule[:prefix]
    rows = [json.loads(line) for line in raw.splitlines()]
    require(len(rows) == len(schedule)*STEPS, "trial missing")
    for i, row in enumerate(rows):
        require((row["i"], row["trial"], row["slot"]) == (i, i//STEPS, i % STEPS)
                and tuple(row[k] for k in ("arm", "seed", "cells", "cycle")) == schedule[i//STEPS],
                "unexpected trial order")
    native, control, board = inputs(folder)
    runs = [trial(folder, rows[j*STEPS:(j+1)*STEPS], native, control)
            for j, entry in enumerate(schedule) if entry[0] != "random"]
    return dict(prefix=prefix, journal_bytes_sha256=sha256(raw).hexdigest(), board=board,
                neural_trials=len(runs), verified_sensor_windows=len(runs)*STEPS,
                scope="Recorded screens held fixed. Root spikes inferred, native sensor spikes matched exactly. "
                      "Counts of changed channels sum per trial. Native-only and template-only spikes compare "
                      "channel and microsecond including multiplicity. Count deltas use template minus native "
                      "with zero-based channel and slot IDs. No downstream predictions.",
                root=total(runs, "root"), sensor=total(runs, "sensor"), trials=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prefix", type=int, help="first N finished trials only, without final journal checksum")
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
