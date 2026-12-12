"""H137. Replay only the gated preview and first available choice at two locations."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np

from observatory import journal
from . import cue_build as build, cue_replay, cue_study as lab, terminal_audit as k
from .audit import require
from .cue_audit import verify_trial
from .cue_score import visible_copy
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .local_check import history
from .local_pattern import observe, patterns
from .pool_actions import cursor


SRC = np.s_[264:283, 381:401]
DST = np.s_[264:283, 461:481]


def shift(frame, letter):
    offset = 10*int(letter)
    require(cursor(frame) == [381+offset, 264] and not frame[DST].any(), "origin or background")
    moved = frame.copy()
    moved[DST], moved[SRC] = frame[SRC], frame[DST]
    changed = np.any(frame != moved, axis=2)
    require(cursor(moved) == [461+offset, 264] and np.array_equal(moved[DST], frame[SRC])
            and not moved[SRC].any() and changed.sum() == 2*changed[SRC].sum() == 2*changed[DST].sum(),
            "translation changed the stimulus")
    return moved


def expose(folder, muted, coupled, image):
    require(muted[0]["image"] == image and all(
        (a["image"], a["sensor"], a["executed"]) == (b["image"], b["sensor"], b["executed"])
        for a, b in zip(muted[:2], coupled[:2], strict=True)), "unmatched muted and coupled images")
    original = [sensor(folder, r) for r in muted[:2]]
    letter = bool(muted[0]["cue"])
    first, second = original
    change = np.any(first != second, axis=2)
    ink = int(np.count_nonzero(second[SRC][:, :10].any(axis=2)))
    require(change.sum() == change[SRC].sum() and not first[SRC][:, 10:].any()
            and (0 < ink < 190 if letter else not change.any()), "unexpected cue or unrelated pixel change")
    return original, [shift(first, False), shift(second, letter)]


def measure(net):
    local = net["local"]
    return dict(active=len(local["active"]), fired=[k.PORTS[p] for p in local["fired"]],
                motor=net["motor"], total=sum(net["motor"]), choice=(net["keys"] or [None])[0],
                visual=len({ch for tick in net["visual_trace"] for ch, _ in tick}))


def compare(a, b):
    x, y = (set(net["local"]["active"]) for net in (a, b))
    require(all(sum(q["motor"][p] for q in net["bins"]) == m
                for net in (a, b) for p, m in enumerate(net["motor"])), "motor accounting")
    return dict(original=measure(a), simulated=measure(b), common=len(x & y),
                active_equal=x == y, drive_equal=a["local"]["drive"] == b["local"]["drive"],
                first_motor_tick=next((i for i, (q, r) in enumerate(zip(a["bins"], b["bins"], strict=True), 1)
                                       if q["motor"] != r["motor"]), None))


def summarize(results):
    letters = results[:26]
    require([r["cue"] for r in results] == [*k.PORTS[:26], None], "cue order")
    summary = {}
    for window in ("preview", "first"):
        pairs = [r[window] for r in letters]
        a, b = ([p[arm] for p in pairs] for arm in ("original", "simulated"))
        changes = lambda field: sum(x[field] != y[field] for x, y in zip(a, b))
        summary[window] = dict(changed_active=sum(not p["active_equal"] for p in pairs),
                               changed_drive=sum(not p["drive_equal"] for p in pairs),
                               changed_fired=changes("fired"), changed_motor_totals=changes("motor"),
                               changed_motor_ticks=sum(p["first_motor_tick"] is not None for p in pairs),
                               changed_choice=changes("choice"),
                               spikes=[sum(r["total"] for r in group) for group in (a, b)])
    for tag, outcome in (("retained", (True, True)), ("lost", (True, False)), ("gained", (False, True))):
        summary[tag] = [r["cue"] for r in letters if
                        tuple(r["first"][arm]["choice"] == r["cue"] for arm in ("original", "simulated")) == outcome]
    return summary


def completed(folder, follow, final=False):
    while True:
        meta = k.read(folder/"meta.json")
        if meta.get("completed") or (not final and len(meta["runs"]) >= 54):
            require(len(meta["runs"]) >= 54 and (meta["protocol"], meta["role"]) == ("H136", "tests")
                    and meta["study"] == journal.fingerprint(folder.parent/"study.json")
                    and meta["setup"] == journal.fingerprint(folder.parent/"setup/meta.json"), "archive")
            return meta
        require(follow, "recording still in progress")
        time.sleep(3)


def prefix(folder, meta, study):
    digest, groups = sha256(), []
    with (folder/"journal.jsonl").open("rb") as stream:
        for i, run in enumerate(meta["runs"][:54]):
            raw = b"".join(stream.readline() for _ in range(5))
            digest.update(raw)
            rows = list(map(json.loads, raw.splitlines()))
            cue_replay.validate(study, run, rows, i)
            arm, ep = build.ARMS[i//27], i%27
            require((run["arm"], run["part"]) == (arm, ep) and
                    all((r["arm"], r["episode"], r["task"], r["slot"], r["cue"]) ==
                        (arm, ep, 14, slot, lab.CUES[ep]) for slot, r in enumerate(rows)) and
                    rows[0]["after"] == rows[1]["image"] and not rows[0]["sent"]
                    and rows[0]["executed"] == study["parent"]["last_action"] and not rows[1]["executed"],
                    "unverified stimulus")
            groups.append(rows)
    return digest.hexdigest(), groups


def finish(folder, first, groups, study, digest, follow):
    meta = completed(folder, follow, True)
    require(len(meta["runs"]) == 108 and meta["runs"][:54] == first["runs"][:54]
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("journal.jsonl", "clock.jsonl", "actions.jsonl", "guest.mp4")}
            and prefix(folder, meta, study)[0] == digest, "recording changed")
    events = k.Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    for i, rows in enumerate(groups):
        run = meta["runs"][i]
        require(journal.fingerprint(folder.parent/run["save"]) == run["after"], "closed state changed")
        last, peak, _ = verify_trial(folder, run, rows, study, 14, lab.CUES[i%27], events, last, peak)
    return journal.fingerprint(folder/"meta.json")


def replay(root, tmp, follow):
    folder = root/"tests"
    study = build.verify(root)
    meta = completed(folder, follow)
    digest, groups = prefix(folder, meta, study)
    image = k.read(root/"setup/meta.json")["entries"][0]["image"]
    binary, source = root/build.program("coupled"), root/"start.nvm"
    model, last, _ = history(source, build.START)
    dims, peak = sizes(binary), 0
    ppm = tmp/"screen.ppm"

    def run(frames, rows, original):
        nonlocal peak
        guard = budget(tmp, k.N, dims, peak)
        previous, outputs = last, []
        with process(binary, k.N, source, expected_tick=build.START) as (info, query):
            for frame, row in zip(frames, rows[:2], strict=True):
                ppm.write_bytes(b"P6\n1280 800\n255\n"+frame.tobytes())
                keys = row["executed"]
                net = query(ppm, keys)
                require(not original or exact(net, row["net"]), f"coupled mismatch at {row['i']}")
                now = frame.sum(axis=2, dtype=np.int16)
                local = observe(model, patterns(previous, now), k.PORTS.index(keys[0]) if keys else None, False)
                require(net["local"] == dict(local, coupled=True), "local encoding or association")
                outputs.append(net)
                previous = now
        require(info["peak"] < guard["reserve"], "resources")
        peak = max(peak, info["peak"])
        return outputs

    results = []
    for ep, (muted, coupled) in enumerate(zip(groups[:27], groups[27:], strict=True)):
        real, shifted = expose(folder, muted, coupled, image)
        a, b = run(real, coupled, True), run(shifted, coupled, False)
        cue = (lab.CUES[ep] or [None])[0]
        if cue:
            copied = visible_copy(*(k.pixels(folder, coupled[1][name]) for name in ("image", "after")))
            require(copied == (coupled[1]["sent"] == [cue]), "visible copy")
        item = dict(cue=cue, trial=coupled[0]["trial"], sent=coupled[1]["sent"],
                    sensors=[r["sensor"] for r in muted[:2]],
                    shifted=[sha256(b"1280,800:"+rgb.tobytes()).hexdigest() for rgb in shifted],
                    preview=compare(a[0], b[0]), first=compare(a[1], b[1]))
        results.append(item)
        print(ep, cue, item["sent"], item["first"]["simulated"]["choice"], flush=True)
    summary = summarize(results)
    print(summary, flush=True)
    manifest = finish(folder, meta, groups, study, digest, follow)
    return dict(protocol="H137", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H137.md")), manifest=manifest,
                journal_prefix=digest, origin=study["parent"]["sha256"], peak=peak, summary=summary, rows=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--follow", action="store_true", help="wait for completed recording and manifest")
    args = cli.parse_args()
    memory_limit(100_000_000)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "keep output separate")
    with TemporaryDirectory(dir=args.output.parent) as work:
        data = replay(args.archive.resolve(), Path(work), args.follow)
    journal.store(args.output, data)
