"""H125. Motor-current interventions on fixed, previously recorded H124 arrivals.

python -B -m intrinsic.regulate_contrast H124 H124_MOTOR_BUILD PRIVATE
The middle argument is the private directory from regulate_motors ... build.
Actions are indexed 1..8 after the gated preview. None denotes silence in an
action list and absence of a difference in a first-difference field.
"""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess

import numpy as np

from observatory import journal
from . import regulate_motors as h
from .audit import require
from .hundred_controls import memory_limit
from .long_audit import checked_lines
from .route_regulation import decode, motors, same_state
from .terminal_audit import N, PORTS, read

MODES = ("original", "zero", "mean")
TASKS = (6, 7, 8, 9, 8, 9)
START = h.START["tests"]


def first(a, b):
    require(len(a) == len(b), "unequal action sequences")
    return next((i for i, (x, y) in enumerate(zip(a, b), 1) if x != y), None)


def pair(left, right):
    """Compare only slices ending at the first original release difference."""
    limit = first(left["original"]["actions"], right["original"]["actions"])
    stop = limit or 8
    results = {}
    for mode in MODES:
        a, b = [branch[mode]["actions"][:stop] for branch in (left, right)]
        changed = [first(branch["original"]["actions"][:stop], variant)
                   for branch, variant in ((left, a), (right, b))]
        supported = min(i or stop for i in changed)
        delta = first(a, b)
        results[mode] = dict(first_difference=delta, first_vs_own_original=changed,
                             supported_through=supported,
                             first_supported_difference=first(a[:supported], b[:supported]),
                             prior_departure=delta is not None and delta > supported,
                             choices_at_difference=None if delta is None else [a[delta-1], b[delta-1]])
    return dict(original_through=stop, modes=results)


def probe(binary, initial, arrivals, current):
    """Override just the 29 local currents before processing the first arrival."""
    changed = [dict(cell, intrinsic_current=current) for cell in initial]
    request = dict(n=N, initial=changed, arrivals=arrivals.tolist())
    output = subprocess.check_output([binary], input=journal.compact(request).encode())
    result, = (r for r in json.loads(output) if r["rate"] is None)
    final, = result["states"]
    spikes = np.asarray(result["spikes"]).reshape(9, 32, len(PORTS))
    require(not result["maintenance"] and np.isin(spikes, [0, 1]).all() and
            not ((arrivals == 0) & spikes.reshape(arrivals.shape)).any(), "unexpected motor event")
    for a, b, count in zip(initial, final, spikes.sum(axis=(0, 1)), strict=True):
        require(same_state(b["intrinsic_current"], current) and b["id"] == a["id"] and
                b["last_homeostasis_update"] == a["last_homeostasis_update"] and
                b["spike_count"] == a["spike_count"]+count, "changed clock, current or spike tally")
    keys = [decode(s, a) for s, a in zip(spikes, arrivals.reshape(spikes.shape), strict=True)]
    return keys, spikes, final


def branch(binary, initial, rows, end, mean, control):
    # This verifies all 288 time steps, impulses, current samples, decoded and
    # gated choices and the complete unmodified endpoint, including clocks.
    h.compare(binary, "tests", None, rows, initial, [end])
    bins = [b for row in rows for b in row["net"]["bins"]]
    arrivals = np.asarray([b["motor_arrivals"] for b in bins])
    original = [next(iter(row["net"]["keys"]), None) for row in rows]
    reference = np.asarray([b["motor"] for b in bins]).reshape(9, 32, len(PORTS))
    variants = {}
    for mode, value in zip(MODES, (None, 0.0, mean), strict=True):
        if mode == "original":
            keys, spikes = original, reference
        else:
            keys, spikes, final = probe(binary, initial, arrivals, value)
            if control:
                require(np.array_equal(spikes, reference) and keys == original and same_state(final, end),
                        "zero-current negative control")
        # A preview winner is blocked. It does not diverge the action history.
        diff = first(original[1:], keys[1:])
        variants[mode] = dict(preview_blocked=keys[0], actions=keys[1:], first_vs_original=diff,
                              supported_through=diff or 8, forced_taps=sum(k is not None for k in keys[1:]),
                              forced_own_spikes=int(spikes[1:].sum()))
    return variants


def evaluate(root, build):
    require(read(build/"build.json") == h.provenance(build), "H123 replay build mismatch")
    study = read(root/"study.json")
    require(study["study"] == "H124" and study["rates"] == h.RATES, "wrong study")
    train, tests = (h.sealed(root, phase) for phase in ("train", "tests"))
    manifests = {}
    for phase in ("train", "tests"):
        audit = read(root/phase/"audit.json")
        manifests[phase] = journal.fingerprint(root/phase/"meta.json")
        require(audit["replayed"] and audit["manifest_sha256"] == manifests[phase], "missing H124 replay")
    rows = checked_lines(root/"tests/journal.jsonl", tests["hashes"]["journal.jsonl"])
    require(len(rows) == 162 and len(tests["runs"]) == 18, "expected 18 tests")
    result = {}
    for j, arm in enumerate(h.RATES):
        parent, = (r for r in train["runs"] if r["arm"] == arm and r["part"] == 1)
        path, digest = parent["save"], parent["after"]
        require(path == f"train/states/{arm}-1.nvm" and parent["tick"]+32*parent["count"] == START,
                "training endpoint")
        initial = motors(root/path, digest, START, N)
        require(all(c["last_update"] == START*10_000 for c in initial), "current would act before preview")
        currents = np.asarray([c["intrinsic_current"] for c in initial], np.float32)
        mean = float(np.float32(math.fsum(currents)/len(PORTS)))
        require(arm != "baseline" or not currents.any(), "nonzero control")
        branches = []
        for part, task in enumerate(TASKS):
            i = j*6+part
            run = tests["runs"][i]
            save = f"tests/states/{arm}-{part}.nvm"
            require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["binary"],
                     run["old"], run["before"], run["previous"], run["save"]) ==
                    (9*i, arm, part, 9, START, arm+"/hold", path, digest, parent["pending"], save),
                    "test origin or timing")
            segment = rows[9*i:9*i+9]
            previous = parent["pending"]
            for row in segment:
                require((row["arm"], row["episode"], row["trial"], row["task"], row["executed"]) ==
                        (arm, part, i, task, previous) and not row["external"], "unexpected test sequence")
                previous = row["sent"]
            require(previous == run["pending"], "pending action")
            end = motors(root/save, run["after"], START+288, N)
            branches.append(branch(build/"reg_tests", initial, segment, end, mean, arm == "baseline"))
        pairs = [pair(branches[i], branches[i+1]) for i in (0, 2, 4)]
        totals = {m: dict(forced_taps=sum(b[m]["forced_taps"] for b in branches),
                          changed_branches=sum(b[m]["first_vs_original"] is not None for b in branches),
                          supported_pairs=sum(p["modes"][m]["first_supported_difference"] is not None for p in pairs))
                  for m in MODES}
        result[arm] = dict(start=digest, currents=currents.tolist(), mean=mean,
                           branches=branches, pairs=pairs, totals=totals)
        print(arm, totals, flush=True)
    return dict(protocol="H125", plan=journal.fingerprint(Path(__file__).with_name("H125.md")),
                source=journal.fingerprint(Path(__file__)), replay=journal.fingerprint(build/"build.json"),
                manifests=manifests, ports=PORTS, tasks=TASKS, start_tick=START, end_tick=START+288,
                fixed_arrivals=True, arms=result)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "build", "private"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    root, build, dest = args.archive.resolve(), args.build.resolve(), args.private.resolve()
    memory_limit(100_000_000)
    out = dest/"contrast.json"
    require(not out.exists() and not dest.is_relative_to(root) and not dest.is_relative_to(build),
            "separate private output required")
    dest.mkdir(exist_ok=True)
    journal.store(out, evaluate(root, build))
