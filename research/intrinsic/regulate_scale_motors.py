"""Reproduce H126 motor states and compare with H123 rate 1 on H106 arrivals.

python -B -m intrinsic.regulate_scale_motors H126 H123_MOTOR PRIVATE
All reported windows and relative ticks are one-based. The first different
action still has the preceding shared feedback. After it, H106 arrivals are
no longer a prediction of the live branch. Checkpoint payload verification
belongs to the separate acquisition audits. Here we read only their headers.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess

import numpy as np

from observatory import journal
from .audit import require
from .hundred_controls import memory_limit
from .long_audit import checked_lines
from .route_regulation import decode, same_state, stats
from .scale_audit import SIZES
from .terminal_audit import PORTS, read

START, STEPS, WIDTH = 48, 4, 32
TICKS = STEPS*WIDTH


def header(path, magic, n, tick):
    with path.open("rb") as stream:
        tag, size = struct.unpack("<8sI", stream.read(12))
        require(tag == magic.encode() and 0 < size <= 16*2**20 and
                path.stat().st_size == 20+size+44*n, "checkpoint layout")
        h = json.loads(stream.read(size))
    require((h["n"], h["seed"], h["tick"]) == (n, 71, tick), "checkpoint identity")
    ids = [n+256, n+257]
    if tick != START:
        ids += [n+256+2*k for k in range(2, len(PORTS))]
    require([c["id"] for c in h["motor"]] == ids, "motor count or order")
    return h["motor"]


def recording(root, protocol):
    folder = root/"live"
    study = read(root/"study.json")
    meta = read(folder/"meta.json")
    require(meta["completed"] and meta["role"] == "live" and meta["protocol"] == study["study"] == protocol
            and meta["study"] == journal.fingerprint(root/"study.json"), "recording identity")
    manifest = journal.fingerprint(folder/"meta.json")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 56 and len(meta["runs"]) == 14, "trial count")
    if protocol == "H106":
        audit = read(folder/"audit.json")
        require(audit["replayed"] and audit["state_hashes_checked"] and audit["manifest_sha256"] == manifest,
                "H106 audit")
        for r in meta["runs"]:
            require(audit["parents"][r["old"]] == r["before"] and
                    audit["endpoints"][r["save"]] == r["after"], "H106 checkpoint references")
    return study, meta, manifest, rows


def validate(run, rows, trial, n, old):
    part = trial % 2
    require((run["trial"], run["arm"], run["cells"], run["part"], run["first"], run["count"], run["tick"],
             run["old"], run["save"]) == (trial, str(n), n, part, trial*STEPS, STEPS, START, old,
                                         f"live/states/{trial}.nvm"), "trial identity")
    previous = run["previous"]
    for slot, r in enumerate(rows):
        require((r["trial"], r["cells"], r["episode"], r["slot"], r["task"], r["role"], r["executed"]) ==
                (trial, n, part, slot, 2+part, "own", previous), "condition or feedback")
        net = r["net"]
        tick = START+slot*WIDTH
        require(not r["external"] and r["sent"] == net["keys"] and len(r["sent"]) <= 1 and
                (net["start"], net["end"], len(net["bins"])) ==
                (tick*10_000+1, (tick+WIDTH)*10_000, WIDTH), "timing or release")
        previous = r["sent"]
    require(previous == run["pending"], "last feedback")


def replay(binary, n, initial, rows, end, live):
    """Verify H106 with maintenance off or H126 with rate one. Return rate one in either case."""
    bins = [b for r in rows for b in r["net"]["bins"]]
    arrivals = np.asarray([b["motor_arrivals"] for b in bins])
    require(arrivals.shape == (TICKS, 29) and arrivals.dtype.kind in "iu" and
            arrivals.min() >= 0 and arrivals.max() <= 256, "arrival counts")
    request = dict(n=n, initial=initial, arrivals=arrivals.tolist())
    runs = json.loads(subprocess.check_output([binary], input=journal.compact(request).encode()))
    require(same_state([x["rate"] for x in runs], [None, .001, .1, 1.]), "unexpected rate table")
    rate = runs[-1]
    samples = np.asarray(rate["maintenance"], dtype=np.float32)
    require(samples.shape == (TICKS//10, 29, 4) and np.isfinite(samples).all(), "maintenance schedule")
    # H123 appends 27 fresh neurons to the two H103 motors. Their currents start at zero.
    start = np.zeros(29, dtype=np.float32)
    start[:2] = [c["intrinsic_current"] for c in initial]
    levels = np.vstack((start, samples[:, :, 0]))
    current = levels[np.arange(1, TICKS+1)//10]
    require(np.max(abs(current)) <= 25 and all(c["last_homeostasis_update"] ==
            (START+10*(TICKS//10))*10_000 for c in rate["states"][0]), "current or maintenance clock")
    if live:
        logged = np.asarray([b["current"] for b in bins], dtype=np.float32)
        require(np.array_equal(logged.view(np.uint32), current.view(np.uint32)), "current mismatch")

    def decode_run(run):
        spikes = np.asarray(run["spikes"])
        require(spikes.shape == arrivals.shape and np.isin(spikes, [0, 1]).all() and
                not ((arrivals == 0) & spikes).any(), "motor impulses")
        windows = spikes.reshape(STEPS, WIDTH, 29)
        keys = [decode(s, a) for s, a in zip(windows, arrivals.reshape(windows.shape), strict=True)]
        return spikes, keys

    spikes, keys = decode_run(rate)
    expected = rate if live else runs[0]
    observed, sent = (spikes, keys) if live else decode_run(expected)
    require(same_state(expected["states"], [end]) and
            np.array_equal(observed, [b["motor"] for b in bins]) and
            np.array_equal(observed.reshape(STEPS, WIDTH, 29).sum(axis=1), [r["net"]["motor"] for r in rows])
            and sent == [next(iter(r["sent"]), None) for r in rows], "original output or state mismatch")
    return dict(arrivals=arrivals, spikes=spikes, keys=keys, current=current, sent=sent,
                updated=int((levels[1:] != levels[:-1]).sum()), at_limit=int((abs(levels[1:]) == 25).sum()))


def first(a, b):
    return next((i for i, (x, y) in enumerate(zip(a, b, strict=True), 1) if x != y), None)


def prefix(control, live, old_rows, new_rows):
    """The first release where any of the three histories splits closes the comparison."""
    original, predicted, actual = control["sent"], control["keys"], live["keys"]
    stop = min(first(original, predicted) or STEPS, first(original, actual) or STEPS)
    ticks = stop*WIDTH
    windows = {}
    for field in ("image", "sensor", "executed"):
        windows[field] = first([r[field] for r in old_rows[:stop]], [r[field] for r in new_rows[:stop]])
    require(windows["executed"] is None, "different action copy before release")
    delta = {}
    for field in ("arrivals", "spikes", "current"):
        a, b = control[field][:ticks], live[field][:ticks]
        if field == "current":
            a, b = a.view(np.uint32), b.view(np.uint32)
        changes = np.flatnonzero(np.any(a != b, axis=1))
        delta[field] = int(changes[0]+1) if changes.size else None
    # With matching motor arrivals the isolated deterministic neurons must agree.
    same = (delta["arrivals"] or ticks+1)-1
    require(all(v is None or v > same for v in (delta["spikes"], delta["current"])) and
            predicted[:same//WIDTH] == actual[:same//WIDTH], "diverged before motor input")
    return dict(through=stop, h106=original[:stop], h123=predicted[:stop], h126=actual[:stop],
                first_h123_vs_h106=first(predicted[:stop], original[:stop]),
                first_h126_vs_h106=first(actual[:stop], original[:stop]),
                first_h126_vs_h123=first(actual[:stop], predicted[:stop]),
                first_input=windows, first_tick=delta)


def audit(root, binary):
    old = root.parent/"H106"
    base, prior, manifest, archived = recording(old, "H106")
    study, meta, live_manifest, rows = recording(root, "H126")
    require(prior["iso"] == meta["iso"] and prior["setup"] == meta["setup"] and
            study["rate"] == 1 and study["prior"] == prior["study"] and
            study["h103"] == base["h103"], "different setup, rate or source")
    trials = []
    for group, n in enumerate(SIZES):
        path = f"H103/H100/states/{2*group}-1.nvm"
        initial = header(root.parent/path, "NV103A01", n, START)
        for part in range(2):
            trial = 2*group+part
            a, b = prior["runs"][trial], meta["runs"][trial]
            ix = slice(STEPS*trial, STEPS*(trial+1))
            before, after = archived[ix], rows[ix]
            validate(a, before, trial, n, path)
            validate(b, after, trial, n, path)
            require(a["before"] == b["before"] == prior["runs"][2*group]["before"] and
                    a["previous"] == b["previous"] == prior["runs"][2*group]["previous"], "parent mismatch")
            ref = replay(binary, n, initial, before, header(old/a["save"], base["magic"], n, START+TICKS), False)
            live = replay(binary, n, initial, after, header(root/b["save"], study["magic"], n, START+TICKS), True)
            shared = prefix(ref, live, before, after)
            summary = stats(range(STEPS), live["keys"], live["spikes"].reshape(STEPS, WIDTH, 29))
            # Keep both tails explicitly separate from the pre-divergence comparison.
            stop = shared["through"]
            tails = dict(h123_forced_arrivals=ref["keys"][stop:], h126_live=live["keys"][stop:])
            trials.append(dict(trial=trial, cells=n, task=2+part, start=a["before"], end=b["after"],
                               prefix=shared, after_split=tails, live_keys=live["keys"], live=summary,
                               maintenance=TICKS//10,
                               updated_cells=live["updated"], at_limit=live["at_limit"],
                               end_current=live["current"][-1].tolist()))
            print(n, part, shared, flush=True)
    prefixes = [t["prefix"] for t in trials]
    totals = dict(prefix_windows=sum(p["through"] for p in prefixes),
                  same_sensor_prefixes=sum(p["first_input"]["sensor"] is None for p in prefixes),
                  same_arrival_prefixes=sum(p["first_tick"]["arrivals"] is None for p in prefixes),
                  same_choice_prefixes=sum(p["first_h126_vs_h123"] is None for p in prefixes),
                  motor_samples=len(trials)*TICKS*len(PORTS), maintenance=len(trials)*(TICKS//10))
    print(totals, flush=True)
    return dict(protocol="H126", source=journal.fingerprint(Path(__file__)), binary=journal.fingerprint(binary),
                h106_manifest=manifest, manifest=live_manifest, checkpoint_headers_only=True,
                start_tick=START, ticks_per_trial=TICKS, relative_index_base=1, ports=PORTS, totals=totals, trials=trials)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "binary", "dest"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.dest.resolve()
    memory_limit(100_000_000)
    output = dest/"summary.json"
    require(not output.exists() and not any(dest.is_relative_to(root.parent/k)
            for k in ("H103", "H106", root.name)), "separate private output required")
    dest.mkdir(exist_ok=True)
    journal.store(output, audit(root, args.binary.resolve()))
