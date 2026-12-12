"""H139. Reproduce completed five-window cases and verify both sensor pathways."""
import argparse
import json
import os
from pathlib import Path
import time

import numpy as np
from observatory import journal, sensory_audit
from .audit import require
from . import cue_replay, cue_sensors, drive_build as build, drive_study as lab
from . import terminal_audit as k, pool_check as optical, phase_check
from .letter_optics import sensor
from .local_build import MAGIC
from .local_check import history
from .local_pattern import patterns

COUNT = len(list(lab.schedule()))


def validate(study, run, rows, condition):
    arm, ep, trial, task, cue = condition
    require((run["first"], run["arm"], run["part"], run["count"], run["binary"], run["old"],
             run["before"], run["tick"], run["save"], run["previous"]) ==
            (trial*5, arm, ep, 5, build.program(arm), "start.nvm", study["parent"]["sha256"], build.START,
             f"tests/states/{arm}-{ep}.nvm", study["parent"]["last_action"]), "trial source")
    require(len(rows) == 5 and all((r["i"], r["arm"], r["trial"], r["episode"], r["task"], r["slot"], r["cue"])
            == (trial*5+i, arm, trial, ep, task, i, cue) for i, r in enumerate(rows)), "case order")


def sensory(root, origin, run, rows):
    (model, last, start_spikes), source, fan = origin
    spikes = start_spikes.copy()
    folder = root/"tests"
    finish = root/run["save"]
    tick = run["tick"]+32*len(rows)
    final = optical.checkpoint(finish, run["after"], MAGIC["coupled"].encode(), tick)
    saved, image, counts = history(finish, tick)
    require(np.array_equal(model.w, saved.w), "learning during test")
    coupled = run["arm"] != "muted"
    images, changes = {}, []
    prev = run["previous"]
    masks = [set(np.flatnonzero(w)) for w in model.w]
    for r in rows:
        require(prev == r["executed"], "previous tap")
        frame = sensor(folder, r)
        images[r["image"], r["sensor"]] = sensory_audit.features(frame, optical.SIDE)["gray"]
        grid = frame.sum(2, dtype=np.int16)
        copied = k.PORTS.index(prev[0]) if prev else None
        active = patterns(last, grid)
        raw = [len(active)-16*len(mask.symmetric_difference(active)) for mask in masks]
        drive = [v-128*int(p == copied) for p, v in enumerate(raw)]
        fired = [p for p, v in enumerate(drive) if v >= 8]
        if copied is not None and drive[copied] < 8 <= raw[copied]:
            changes.append(r["i"])
        require(r["net"]["local"] == dict(active=active, drive=drive, fired=fired, coupled=coupled,
                contacts=sum(map(len, masks)), up=0, down=0, formed=0, removed=0), "contact or inhibition")
        for p in fired:
            spikes[p] += 1
        for sub, b in enumerate(r["net"]["bins"]):
            require(b["copy"] == [sub == 0 and prev == [key] for key in k.PORTS] and
                    b["relay"] == [int(coupled and 1 <= sub <= 8 and p in fired) for p in range(len(k.PORTS))],
                    "copy or delayed motor input")
        last, prev = grid, r["sent"]
    require(np.array_equal(image, last) and prev == run["pending"] and counts == spikes, "checkpoint")
    data = phase_check.sensory("poisson", rows, run["tick"], source, (*final, None), lambda a,b: images[a,b], fan)
    return dict(blocked=changes, counts=counts, **data)


def collect(root, dest, mode, follow):
    study = build.verify(root)
    folder = root/"tests"
    require(not dest.resolve().is_relative_to(root.resolve()), "private target")
    dest.mkdir(exist_ok=True)
    state = cue_sensors.initial(root, study) if mode == "sensors" else None
    with (folder/"journal.jsonl").open() as stream:
        for condition in lab.schedule():
            i = condition[2]
            while True:
                meta = k.read(folder/"meta.json")
                require(meta["study"] == journal.fingerprint(root/"study.json") and meta["protocol"] == "H139",
                        "recording changed")
                if len(meta["runs"]) > i:
                    break
                require(follow and not meta.get("completed"), "missing completed trial")
                time.sleep(2)
            run = meta["runs"][i]
            rows = [json.loads(stream.readline()) for _ in range(5)]
            validate(study, run, rows, condition)
            path = dest/f"{i}.json"
            record = dict(mode=mode, trial=i, source=journal.fingerprint(Path(__file__)),
                          history=cue_replay.identity(run, rows), after=run["after"])
            if path.exists():
                old = k.read(path)
                require(all(old[v] == q for v, q in record.items()), "changed trial")
                continue
            if mode == "sensors":
                result = sensory(root, state, run, rows)
            else:
                result = dict(peak=k.replay(root, "tests", study, dict(runs=[run]), [None]*(i*5)+rows))
            journal.store(path, dict(**record, **result))
            print(mode, i+1, run["arm"], flush=True)


def receipts(folder, mode, runs, rows):
    require(len(runs) == COUNT and len(rows) == COUNT*5, "incomplete study")
    data = []
    for i, run in enumerate(runs):
        report = k.read(folder/f"{i}.json")
        require((report["source"], report["mode"], report["trial"], report["after"], report["history"]) ==
                (journal.fingerprint(Path(__file__)), mode, i, run["after"],
                 cue_replay.identity(run, rows[5*i:5*i+5])), "changed history")
        data.append(report)
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("target", type=Path)
    cli.add_argument("mode", choices=("sensors", "replay"))
    cli.add_argument("--follow", action="store_true")
    args = cli.parse_args()
    collect(args.archive.resolve(), args.target.resolve(), args.mode, args.follow)
