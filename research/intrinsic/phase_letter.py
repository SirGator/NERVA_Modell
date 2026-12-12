"""H133. Fork the gated LS window with the same cursor and a different second cell."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .binding_exposure import key_events
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .phase_build import verify, PROFILES, START
from .phase_check import rates
from .phase_imitation import motor
from .pool_actions import cursor
from .terminal_audit import read, N


FIRST = np.s_[264:283, 381:391]
CELL = np.s_[264:283, 391:401]


def demo(folder, rows, check, donor):
    keys = ("p", "w", "d") if donor else ("l", "s", "ret")
    frames = []
    for j, (row, key) in enumerate(zip(rows, keys, strict=True)):
        check(row)
        require((row["demo_task"], row["task"], row["external"], row["sent"], row["role"]) ==
                (int(donor), 8+int(donor), [key], [], "observe"), "unverified demonstration")
        if j:
            require(rows[j-1]["after"] == row["image"] and not row["executed"],
                    "gap or action feedback during observation")
        frames.append(sensor(folder, row))
        require(cursor(frames[-1]) == [381+10*j, 264], "unexpected terminal cursor")
    empty, one, two = frames
    require(not empty[CELL].any() and np.array_equal(one[FIRST], two[FIRST]) and
            all(0 < np.count_nonzero(two[box].any(axis=2)) < 190 for box in (FIRST, CELL)),
            "unclear terminal cells")
    return frames


def substitute(actual, patch):
    require(actual[CELL].shape == patch.shape == (19, 10, 3) and patch.dtype == actual.dtype,
            "wrong cell dimensions")
    alternative = actual.copy()
    alternative[CELL] = patch
    changed = np.any(actual != alternative, axis=2)
    count = int(changed.sum())
    require(0 < count == changed[CELL].sum() and cursor(actual) == cursor(alternative) == [401, 264],
            "empty intervention or change beyond second glyph")
    return alternative, count


def gray(frame):
    return sensory_audit.features(frame, 64)["gray"]


def trace(net):
    spikes = np.zeros((32, 3*4096), np.int32)
    require(len(net["visual_trace"]) == len(net["bins"]) == 32, "wrong window length")
    for tick, events in enumerate(net["visual_trace"]):
        for ch, count in events:
            require(0 <= ch < 3*4096 and count > 0 and not spikes[tick, ch], "bad receptor index")
            spikes[tick, ch] = count
    spikes = spikes.reshape(32, 3, 4096)
    require(spikes.sum(axis=2).tolist() == [b["planes"] for b in net["bins"]], "spike totals")
    return spikes


def response(net):
    s, w = motor(net, "s"), motor(net, "w")
    return dict(s, w_spikes=w["target"], w_arrivals=w["arrivals"])


def contrast(a, b, hz, other):
    require((a["start"], a["end"]) == (b["start"], b["end"]) and
            not any(any(t["copy"]) for net in (a, b) for t in net["bins"]), "timing or feedback")
    spikes = np.abs(trace(a)-trace(b))
    first = {k: next((j for j, (x, y) in enumerate(zip(a["bins"], b["bins"]), 1)
                      if x[k] != y[k]), None)
             for k in ("signature", "core", "motor_arrivals", "motor", "current")}
    first["receptor"] = next((j for j, sp in enumerate(spikes, 1) if sp.any()), None)
    return dict(response(b), same_output=exact(a, b), first_tick=first,
                changed_rates=np.count_nonzero(hz != other, axis=1).tolist(),
                abs_hz=np.abs(hz.astype(float)-other).sum(axis=1).tolist(),
                abs_spikes=spikes.sum(axis=(0, 2)).tolist())


def comparison(folder, trial, donor, check, fork, source):
    empty, previous, actual = demo(folder, trial, check, False)
    w = demo(folder, donor, check, True)[2]
    row = trial[2]
    before = gray(previous)
    hz = rates(gray(actual), before, row["arm"])[0]
    item = dict(arm=row["arm"], exercise=33+row["episode"], donor=33+donor[2]["episode"],
                i=row["i"], donor_i=donor[2]["i"], initial=journal.fingerprint(source),
                sensors=[r["sensor"] for r in trial+donor], actual=response(row["net"]))
    for name, patch in (("w", w[CELL]), ("blank", empty[CELL])):
        altered, pixels = substitute(actual, patch)
        alternative = fork(row, altered)
        other = rates(gray(altered), before, row["arm"])[0]
        item[name] = dict(contrast(row["net"], alternative, hz, other), pixels=pixels,
                          sensor=sha256(b"1280,800:"+altered.tobytes()).hexdigest())
    return item


def replay(root, tmp):
    record = verify(root)
    folder = root/"train"
    meta = read(folder/"meta.json")
    audit = read(folder/"audit.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and meta["completed"] and meta["study"] == journal.fingerprint(root/"study.json")
            and all(meta["hashes"][k] == journal.fingerprint(folder/k)
                    for k in ("journal.jsonl", "actions.jsonl")), "unverified training archive")
    rows = list(journal.entries(folder))
    check = key_events(folder)
    require(len(rows) == 512 and len(meta["runs"]) == 8, "missing training data")
    ppm = tmp/"screen.ppm"
    peak = 0
    snapshots, results = {}, []
    for index, run in enumerate(meta["runs"]):
        arm, part = PROFILES[index//2], index%2
        tick = START+2048*part
        first = 64*index
        old = f"train/states/{arm}-0.nvm" if part else "start.nvm"
        end = f"train/states/{arm}-{part}.nvm"
        require((run["first"], run["arm"], run["part"], run["tick"], run["count"], run["old"],
                 run["save"], run["binary"]) == (first, arm, part, tick, 64, old, end, arm+"/balanced"),
                "training chain")
        source, binary = root/old, root/run["binary"]
        require(journal.fingerprint(source) == run["before"] == (snapshots[old] if part else
                record["artifacts"]["start.nvm"]), "unverified initial state")
        dims = sizes(binary)
        batch = rows[first:first+64]
        require(all((r["i"], r["arm"], r["episode"], r["slot"]) ==
                    (first+j, arm, 4*part+j//16, j%16) for j, r in enumerate(batch)), "window order")

        def segment(start, stop, save=None, altered=None):
            nonlocal peak
            guard = budget(tmp, N, dims, peak)
            with process(binary, N, source, save, expected_tick=tick+32*start) as (info, query):
                for r in batch[start:stop]:
                    if altered is None:
                        journal.restore_frame(folder, r["sensor"], ppm)
                    else:
                        ppm.write_bytes(b"P6\n1280 800\n255\n"+altered.tobytes())
                    net = query(ppm, r["executed"])
                    if altered is None:
                        require(exact(net, r["net"]), f"original mismatch at {r['i']}")
            require(info["peak"] < guard["reserve"], "resources")
            peak = max(peak, info["peak"])
            return net

        def fork(row, altered):
            j = row["i"]-first
            return segment(j, j+1, altered=altered)

        # Split the unmodified path just before each LS response. All three
        # continuations read the same native checkpoint, including RNG state.
        for start, stop in ((0, 2), (2, 50), (50, 64)):
            destination = tmp/f"{stop}.nvm"
            segment(start, stop, save=destination)
            source = destination
            if stop < 64:
                donor = 16 if stop == 2 else 32
                item = comparison(folder, batch[stop-2:stop+1], batch[donor:donor+3], check, fork, source)
                results.append(item)
                print(arm, item["exercise"], [item[k]["choice"] for k in ("actual", "w", "blank")],
                      flush=True)
        snapshots[end] = journal.fingerprint(source)
        require(snapshots[end] == run["after"] == journal.fingerprint(root/end), "checkpoint mismatch")
        for stop in (2, 50, 64):
            (tmp/f"{stop}.nvm").unlink()
    return dict(protocol="H133", manifest=audit["manifest_sha256"], source=journal.fingerprint(Path(__file__)),
                original_windows_checked=len(rows), snapshots=snapshots, peak=peak, rows=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    memory_limit(100_000_000)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "keep output separate")
    with TemporaryDirectory(dir=args.output.parent) as work:
        result = replay(args.archive.resolve(), Path(work))
    journal.store(args.output, result)
