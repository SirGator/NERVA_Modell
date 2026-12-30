"""Audit timing on physical impulses, including early spikes and refractory periods."""

from collections import defaultdict
from math import exp

import numpy as np

from sensory_organization.audit_temporal import observed
from sensory_organization.temporal_replay import (
    amplitudes,
    crossing,
    prediction_crossings,
    relay,
    route,
    wiring,
)

from .budget_replay import verify

FIELD = (1 << 128) - 1
ORIGINAL = (1 << 675) - 1
STAMP = 600


def bits(x):
    return sum(1 << int(i) for i in np.flatnonzero(x))


def row(mask):
    return np.unpackbits(
        np.frombuffer(mask.to_bytes(16, "little"), dtype=np.uint8), bitorder="little"
    )[None, :]


def front(external, clock, tissue=None):
    """Build the new region's spikes and the input to the original circuit."""
    if not clock:
        return {}, external
    if ("onset" in clock) != (tissue is not None):
        raise ValueError("missing or unexpected clock input")
    signals = defaultdict(int)
    arrivals = defaultdict(dict)

    def add(t, dst, w):
        data = arrivals[t]
        data[dst] = data.get(dst, 0.0) + w

    trigger = None
    last = 0
    voltage = np.float32(0)
    if tissue is not None:
        for t, b in tissue.items():
            signals[t] |= b << 937
    pulses = defaultdict(float)
    delayed = clock.get("onset", {}).get("suppression")
    if tissue is None or delayed:
        for t, b in external.items():
            pulses[t + 50] += b.bit_count()
    if "inhibitory_copy" in clock:
        if tissue is not None:
            raise ValueError("two inhibitory timing populations")
        copy = clock["inhibitory_copy"]
        for t, b in external.items():
            signals[t + 20] |= b << 937
            pulses[t + 20 + copy["delay"]] -= b.bit_count() * float(np.float32(copy["strength"]))
    if tissue is not None:
        seen = 0
        for t, b in sorted(tissue.items()):
            if delayed:
                if clock["onset"].get("paired_relay"):
                    # The inhibitory cells stay refractory for the whole
                    # trial. The earliest of each pair recruits the relay.
                    firing = np.unpackbits(
                        np.frombuffer(b.to_bytes(48, "little"), dtype=np.uint8), bitorder="little"
                    ).reshape(192, 2)
                    b = bits(firing.any(axis=1)) & ~seen
                    if not b:
                        continue
                    seen |= b
                    signals[t + 20] |= b << 1321
                pulses[t + delayed["delay"]] -= b.bit_count() * float(
                    np.float32(delayed["strength"])
                )
            else:
                pulses[t + 30] += b.bit_count()
    for t, charge in sorted(pulses.items()):
        if not charge:
            continue
        factor = np.float32(exp(np.float32(last - t) / np.float32(clock.get("trigger_tau", 200))))
        voltage = voltage * factor + np.float32(charge)
        last = t
        if voltage >= clock["threshold"]:
            trigger = t
            break
    for t, b in sorted(external.items()):
        signals[t] |= b << 675
        indices = b
        while indices:
            i = indices & -indices
            add(t + clock.get("hold_delay", 100), i.bit_length() - 1, clock["drive"])
            indices ^= i
    if trigger is not None:
        signals[trigger] |= 63 << 931
        for offset in (0, 2400, 3600):
            t = trigger + 500 + offset
            # A common pulse to all 128 cells. The subsequent reversal
            # is ignored only by cells that have already crossed threshold.
            for j in range(128):
                add(t, j, clock["pulse"])
                add(t + 1, j, -clock["cancel"])
    tau = np.float32(clock["integration"])
    charge = [0.0] * 128
    at = [0] * 128
    ready = [0] * 128
    eye = defaultdict(int)
    for t, data in sorted(arrivals.items()):
        for j, w in data.items():
            if t < ready[j]:
                continue
            factor = np.float32(exp(np.float32(at[j] - t) / tau))
            charge[j] = np.float32(charge[j]) * factor + np.float32(w)
            at[j] = t
            if charge[j] >= 1:
                signals[t] |= 1 << (803 + j)
                eye[t + 50] |= 1 << j
                charge[j] = 0.0
                ready[j] = t + clock.get("hold_refractory", 300)
    return dict(signals), dict(eye)


def split(trial, clock, region=None, *, practice=False):
    spikes = observed(trial)
    offset = STAMP if clock else 0
    external = {t: b for t, h in spikes.items() if (b := h >> (675 if clock else 0) & FIELD)}
    tissue = None
    if region is not None:
        tissue, count = region(external, practice=practice)
        if count != trial["changes"][3:]:
            raise ValueError("different number of local timing updates")
    emitted, eye = front(external, clock, tissue)
    if {t: b & ~ORIGINAL for t, b in spikes.items() if b >> 675} != emitted:
        raise ValueError("unexpected activity in the clock or its memory cells")
    if eye != {t: b & FIELD for t, b in spikes.items() if b & FIELD}:
        raise ValueError("different release from the short-term store")
    inside = {t - offset: b & ORIGINAL for t, b in spikes.items() if b & ORIGINAL}
    if inside and min(inside) < 1:
        raise ValueError("activity before the expected first release")
    return external, inside


def reduced(trial, record):
    return {
        "changes": trial["changes"][:3],
        "events": [[t, format(b, "x")] for t, b in record.items()],
    }


def audit_practice(z, region=None):
    """Replay the actual lessons and nominal panel with their original time origin."""
    clock = z["timed_visual"].get("clock")
    n = 156
    data = {k: z[k] for k in ("seed", "boundaries")}
    data["weights"] = z["weights"][:3]
    data["cells"] = 675
    data["contacts"] = 20192
    data["timed_visual"] = {k: v for k, v in z["timed_visual"].items() if k != "clock"}
    for kind, items in (("training", z["training"]), ("tests", z["tests"][:n] + z["tests"][-1:])):
        if kind == "tests" and region is not None:
            region.verify(z)
            if "timing_probe" in z:
                region.apply_probe(z)
        data[kind] = [
            reduced(t, split(t, clock, region, practice=kind == "training")[1]) for t in items
        ]
    charge = {}
    return verify(data, probe_charge=charge), data, charge


def direct(z, charge):
    """Return a verifier for probes whose effective retinal arrivals are off schedule."""
    decay, detectors = wiring(z["seed"], 675, native=True)
    cfg = z["timed_visual"]
    region = cfg["regulator"]
    w, motor, predict = [np.asarray(a).reshape(32, 128).T for a in z["weights"][:3]]
    image_gate = amplitudes(w, decay[:128, 192:224])
    guide = amplitudes(predict, decay[:128, 640:672])
    movement = amplitudes(motor, decay[480:608, 608:640])
    low, high = map(np.float32, (cfg["low"], cfg["high"]))
    limits = np.tile(low + (high - low) * (np.arange(8, dtype=np.float32) / 7), 4)
    low, high = map(np.float32, (region["low"], region["high"]))
    guide_limits = np.tile(low + (high - low) * np.arange(8, dtype=np.float32) / 7, 4)
    src = 192 + np.tile(np.arange(8), 4) + 16 * np.repeat([0, 1], 16)
    sides = np.repeat([0, 1], 16) ^ int(region["opposite"])
    demo = np.zeros((1, 32), dtype=np.uint8)

    def verify_one(record):
        # Presynaptic impulses of the loop are used as proposed causes,
        # then checked at every cell, including the original sources.
        expected = defaultdict(int)
        eye = {t: row(b & FIELD) for t, b in record.items() if b & FIELD}
        if not eye:
            if record:
                raise ValueError("internal activity without an effective input")
            return
        bursts = {}
        ready = np.zeros((1, 32))
        for t, x in eye.items():
            expected[t] |= bits(x)
            fired = (x @ detectors > 0) & (ready <= t + 150)
            ready[fired] = t + 450
            if fired.any():
                bursts[t + 150] = fired
                expected[t + 150] |= bits(fired) << 160

        def spikes(lo):
            for t, b in record.items():
                group = b >> lo & 0xFFFFFFFF
                if group:
                    yield t, row(group)[:, :32]

        arrivals = {t + 7300: x @ guide for t, x in eye.items()}
        for t, y in spikes(192):
            arrivals[t + 100] = arrivals.get(t + 100, 0.0) + y[:, src - 192] * amplitudes(
                region["collateral"], decay[src, 640]
            )
        guard = {t + 2400: y @ amplitudes(0.1, decay[608:640, 674]) for t, y in spikes(608)}
        feedback = {}
        for t, g in crossing(guard, 2.0, 200.0).items():
            if g.any():
                expected[t] |= 1 << 674
                arrivals[t + 7300] = arrivals.get(t + 7300, 0.0) - region["primer"]
                p = region["practice"]
                feedback[t + p["delay"]] = amplitudes(-p["strength"], decay[674, 192:224])
        signals = {}
        for t, y in prediction_crossings(arrivals, guide_limits, 0, initial=charge).items():
            if y.any():
                expected[t] |= bits(y) << 640
                a, b, c, d = y.reshape(4, 8).sum(axis=1).astype(int)
                signals[t + 50] = np.array([[a - d, c - b]])
        for t, y in crossing(signals, region["threshold"], 100.0).items():
            if y.any():
                expected[t] |= bits(y) << 672
                at = t + region["delay"]
                feedback[at] = feedback.get(at, 0.0) - y[:, sides] * amplitudes(
                    region["veto"], decay[672, 192:224]
                )
        support = {t: x @ image_gate for t, x in eye.items()}
        gates = route(cfg, decay, eye, bursts, demo, support, feedback)
        for t, x in gates.items():
            if x.any():
                expected[t] |= bits(x) << 192
        code = np.zeros((1, 128), dtype=bool)
        impulses = {}
        for t, x in sorted(relay(cfg, decay, eye, gates).items()):
            expected[t] |= bits(x) << 224
            active = (x[:, :128] | x[:, 128:]) & ~code
            code |= active
            if active.any():
                expected[t + 200] |= bits(active) << 480
                impulses[t + 400] = active @ movement
        for t, y in crossing(impulses, limits, 600.0).items():
            if y.any():
                expected[t] |= bits(y) << 608
        if expected != record:
            at = min(t for t in record.keys() | expected.keys() if record.get(t) != expected.get(t))
            delta = record.get(at, 0) ^ expected.get(at, 0)
            raise ValueError(
                ("off-time mismatch", z["seed"], at, (delta & -delta).bit_length() - 1)
            )

    return verify_one
