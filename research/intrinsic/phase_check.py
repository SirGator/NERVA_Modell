"""H131 independent optical, receptor and motor checks on completed recordings.

python -B -m intrinsic.phase_check H131 PRIVATE build
python -B -m intrinsic.phase_check H131 PRIVATE train
python -B -m intrinsic.phase_check H131 PRIVATE tests

The original H128 motor replay continues the existing maintenance clock.
Every visual channel is reconstructed from the recorded sensor images.
"""
import argparse
from collections import Counter
from functools import lru_cache
import json
import os
from pathlib import Path
import struct

import numpy as np

from observatory import journal, sensory_audit
from . import binding_check as motor, phase_build as study, pool_check as optical
from .audit import require
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .phase_replay import receptor as periodic
from .pool_check import CHANNELS, PIXELS, TICKS, TICK_US, WINDOW
from .terminal_audit import PORTS, read

PROFILES, START = study.PROFILES, study.START
TESTS = tuple(a+str(k) for a in PROFILES for k in (4, 8))


def phases(path, enabled, tick):
    # Called after checkpoint() verifies size, magic, digest and Poisson layout.
    with path.open("rb") as stream:
        _, n = struct.unpack("<8sI", stream.read(12))
        require(n <= 32*2**20, "header size")
        encoder = json.loads(stream.read(n)).get("phase")
    require((encoder is not None) == (enabled and tick > START), "wrong encoder family")
    if encoder is None:
        return None
    require(encoder["pending"] == dict(completed_until=tick*TICK_US, events=[]) and
            len(encoder["channels"]) == CHANNELS-PIXELS, "phase clock or count")
    return [(v["anchor"], v["phase"], v["rate_hz"], v["emitted"], v["next_spike"])
            for v in (encoder["channels"][str(i)] for i in range(PIXELS, CHANNELS))]


def load(path, digest, tick, profile):
    magic = study.MAGIC["poisson" if tick == START else profile].encode()
    initial = optical.checkpoint(path, digest, magic, tick)
    phases_before = phases(path, profile.startswith("phase"), tick)
    cells = motor.motors(path, digest, tick, motor.N)
    return (*initial, phases_before), cells


def rates(now, previous, profile):
    hz, capped = optical.rates(now, previous, "mixed")
    if profile.endswith("quarter"):
        # Reduce gain on the unbounded positive and negative changes.
        diff = now-previous
        contrast = np.stack((np.maximum(diff, 0), np.maximum(-diff, 0)))
        raw = ((contrast*np.float32(120.)).astype(np.float64)*(optical.CHANGE/4)).astype(np.float32)
        capped[1:] = np.count_nonzero(raw > 120, axis=1)
        hz[1:] = np.minimum(raw, np.float32(120.))
    return hz, capped


def sensory(profile, rows, tick, initial, final, frames, fan):
    gray, poisson, cells, prior_phase = initial
    expected_gray, expected_poisson, expected_cells, expected_phase = final
    start = tick*TICK_US
    enabled = profile.startswith("phase")
    switching = enabled and tick == START
    require((expected_phase is not None) == enabled and (prior_phase is not None) ==
            (enabled and not switching), "wrong phase history")
    series, clipped, observed = [], [], []
    for j, r in enumerate(rows):
        net = r["net"]
        require((net["start"], net["end"], len(net["bins"]), len(net["visual_trace"])) ==
                (start+j*WINDOW+1, start+(j+1)*WINDOW, TICKS, TICKS), "observation interval")
        current = frames(r["image"], r["sensor"])
        hz, cap = rates(current, gray, profile)
        series.append(hz)
        clipped.append(cap)
        gray = current
        observed.extend(zip(net["visual_trace"], net["bins"], strict=True))
    require(np.array_equal(gray, expected_gray), "last optical memory")
    trace = [Counter() for _ in observed]
    raw = [0, 0, 0]
    takeover = [0, 0]
    due = [s[4]-start for s in poisson[PIXELS:] if s[4] is not None] if switching else []
    for ch, history in enumerate(np.stack(series).reshape(len(rows), CHANNELS).T):
        old, cell = poisson[ch], cells[ch]
        if enabled and ch >= PIXELS:
            i = ch-PIXELS
            if switching:
                # The last Poisson signal is zero at start+1. Honor any prior
                # crossing due by that instant before continuing the same cell.
                old, cell, emitted = optical.receptor(ch, start, old, cell, [0.], trace)
                takeover[i//PIXELS] += emitted
                raw[ch//PIXELS] += emitted
            require(old[3:] == (0., None), "nonempty legacy stream")
            phase = None if switching else prior_phase[i]
            phase, cell, n = periodic(ch, start, phase, cell, history.tolist(), trace)
            require(phase == expected_phase[i], f"phase state at {ch}")
        else:
            old, cell, n = optical.receptor(ch, start, old, cell, history.tolist(), trace)
        require(old == expected_poisson[ch], f"Poisson state at {ch}")
        require(cell == expected_cells[ch], f"receptor state at {ch}")
        raw[ch//PIXELS] += n

    counts = np.zeros((len(rows), 2, 3), dtype=np.int64)
    for j, (events, (logged, b)) in enumerate(zip(trace, observed, strict=True)):
        require(logged == [[ch, n] for ch, n in events.items()], f"channel pulses at {tick+j+1}")
        planes, delivered = [0]*3, [0]*3
        for ch, n in events.items():
            planes[ch//PIXELS] += n
            delivered[ch//PIXELS] += n*fan[ch]
        require((b["planes"], b["fan"], b["visual"], b["visual_arrivals"]) ==
                (planes, delivered, sum(planes), sum(delivered)), f"delivery at {tick+j+1}")
        counts[j//TICKS] += (planes, delivered)
    planes, delivered = counts.sum(axis=0)
    return dict(raw=raw, planes=planes.tolist(), fan=delivered.tolist(), windows=counts.tolist(),
                rejected=(raw-planes).tolist(), capped=np.sum(clipped, axis=0).tolist(),
                peak_hz=np.max(series, axis=(0, 2)).tolist(), switching=switching, legacy=takeover,
                first_pending_change_us=min(due, default=None))


def origins(root, phase):
    record = study.verify(root)
    parent = record["parent"]
    states = {"start": ("start.nvm", parent["sha256"], parent["last_action"], START)}
    for section in (("train", "tests") if phase == "tests" else ("train",)):
        meta = read(root/section/"meta.json")
        require(meta.get("completed") and (meta["protocol"], meta["role"], meta["study"], meta["setup"]) ==
                ("H131", section, journal.fingerprint(root/"study.json"), record["setup"]), "manifest identity")
        test = section == "tests"
        arms, parts, steps = (TESTS, 4, 17) if test else (PROFILES, 2, 64)
        require(len(meta["runs"]) == len(arms)*parts, "branch count")
        records = []
        for i, run in enumerate(meta["runs"]):
            arm, part = arms[i//parts], i % parts
            profile = arm[:-1] if test else arm
            binary = profile+("/hold" if test else "/balanced")
            old, digest, previous, tick = states[arm if test else profile+"4" if part else "start"]
            save = f"{section}/states/{arm}-{part}.nvm"
            require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["binary"],
                     run["old"], run["before"], run["previous"], run["save"]) ==
                    (i*steps, arm, part, steps, tick, binary, old, digest, previous, save), "branch origin")
            records.append((run, profile))
            if not test:
                states[arm+str((part+1)*4)] = (save, run["after"], run["pending"], tick+steps*TICKS)
    return meta, records


def validate(run, rows, test):
    previous = run["previous"]
    for j, r in enumerate(rows):
        i = run["first"]+j
        trial, slot = divmod(i, 17 if test else 16)
        ep = trial % (4 if test else 8)
        task = (8, 9, 12, 13)[ep] if test else (8, 9, 9, 8)[ep % 4]
        role = ("preview" if test and slot == 0 else "observe" if not test and slot < 6 else "own")
        demo = task % 2 if role == "observe" else -1
        sequence = (("l", "s", "ret"), ("p", "w", "d", "ret"))[demo] if demo != -1 else ()
        keys = [sequence[slot]] if slot < len(sequence) else []
        require((r["i"], r["arm"], r["trial"], r["episode"], r["slot"], r["task"], r["role"],
                 r["demo_task"], r["external"], r["executed"]) ==
                (i, run["arm"], trial, ep, slot, task, role, demo, keys, previous), f"history at {i}")
        for k, b in enumerate(r["net"]["bins"]):
            require(b["copy"] == [k == 0 and previous == [key] for key in PORTS], f"motor copy at {i}/{k}")
        previous = r["sent"]
    require(run["pending"] == previous, "pending action")


def audit(root, dest, phase):
    output = dest/(phase+".json")
    require(not output.exists() and read(dest/"build.json") == motor.provenance(dest), "build or output identity")
    folder = root/phase
    meta, runs = origins(root, phase)
    digest = journal.fingerprint(folder/"journal.jsonl")
    require(digest == meta["hashes"]["journal.jsonl"], "journal mismatch")
    entries = iter(journal.entries(folder))
    fan = optical.fanout().ravel().tolist()

    @lru_cache(maxsize=256)
    def frames(image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        return sensory_audit.features(rgb, optical.SIDE)["gray"]

    cached = lru_cache(maxsize=3)(load)
    reports, joined = [], {}
    test = phase == "tests"
    for run, profile in runs:
        arm, part, tick = run["arm"], run["part"], run["tick"]
        rows = [next(entries) for _ in range(run["count"])]
        validate(run, rows, test)
        before, initial = cached(root/run["old"], run["before"], tick, profile)
        after, end = cached(root/run["save"], run["after"], tick+len(rows)*TICKS, profile)
        optics = sensory(profile, rows, tick, before, after, frames, fan)
        require(initial[0]["last_homeostasis_update"] == motor.last_due(tick)*TICK_US, "motor clock")
        summary, arrivals, result = motor.compare(dest/"motor", tick, initial, end, rows, not test)
        if not test:
            if part == 0:
                start, first, left = initial, arrivals, result
            else:
                full = motor.replay(dest/"motor", START, start, np.concatenate((first, arrivals)), True)
                require(all(full[k] == left[k]+result[k] for k in ("maintenance", "spikes"))
                        and full["states"] == result["states"], "motor restart mismatch")
                joined[arm] = dict(ticks=len(full["spikes"]), maintenance=len(full["maintenance"]))
        reports.append(dict(arm=arm, part=part, first=run["first"], tick=tick,
                            before=run["before"], after=run["after"], motor=summary, **optics))
        print(arm, part, optics["planes"], optics["fan"], summary["spikes"], summary["first_due"],
              summary["last_due"], summary["maintenance"], flush=True)
    require(next(entries, None) is None, "unattached windows")
    journal.store(output, dict(protocol="H131", role=phase, ports=PORTS, runs=reports, continuous=joined,
                  plane_order=["brightness", "on", "off"], window_order=["planes", "fan"], journal=digest,
                  windows=sum(r["count"] for r, _ in runs), manifest=journal.fingerprint(folder/"meta.json"),
                  training=journal.fingerprint(root/"train/meta.json"), build=journal.fingerprint(dest/"build.json"),
                  source=journal.fingerprint(Path(__file__))))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("phase", choices=("build", "train", "tests"))
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.private.resolve()
    require(not dest.is_relative_to(root), "keep outputs outside the archive")
    memory_limit(100_000_000)
    dest.mkdir(exist_ok=True)
    if args.phase == "build":
        motor.build(dest)
    else:
        audit(root, dest, args.phase)
