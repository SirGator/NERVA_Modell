"""H145. Replay each sealed trial, plus independent checks of sensory and motor paths."""
import argparse
import json
import os
from pathlib import Path
import time

import numpy as np
from observatory import journal, sensory_audit
from .audit import require
from . import cue_replay, cue_sensors, tail_motor, phase_check, pool_check as optical
from . import terminal_audit as k, tail_study as lab
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns

SLOTS = lab.WINDOWS
COUNT = len(list(lab.schedule()))


def validate(study, run, rows, condition):
    arm, ep, trial, task, cue = condition
    require((run["first"], run["arm"], run["part"], run["count"], run["binary"], run["old"],
             run["before"], run["tick"], run["save"], run["previous"]) ==
            (trial*SLOTS, arm, ep, SLOTS, lab.build.program(arm), "start.nvm", study["parent"]["sha256"], lab.build.START,
             f"tests/states/{arm}-{ep}.nvm", study["parent"]["last_action"]), "trial source")
    require(len(rows) == SLOTS, "window count")
    previous = run["previous"]
    for i, row in enumerate(rows):
        expect = lab.demonstration(cue, i)
        sent = row["net"]["keys"] if i >= 2 else []
        require((row["i"], row["arm"], row["trial"], row["episode"], row["task"], row["slot"], row["cue"],
                 row["role"], row["external"], row["sent"], row["executed"]) ==
                (trial*SLOTS+i, arm, trial, ep, task, i, cue, "own" if i >= 2 else "observe",
                 expect, sent, previous), "timing, gate or feedback")
        previous = sent
    require(run["pending"] == previous, "pending feedback")


def sensory(root, origin, run, rows):
    (model, last, start_spikes), source, fan = origin
    spikes = start_spikes.copy()
    folder = root/"tests"
    finish = root/run["save"]
    tick = run["tick"]+32*len(rows)
    final = optical.checkpoint(finish, run["after"], lab.build.MAGIC[lab.build.profile(run["arm"])].encode(), tick)
    saved, image, counts = history(finish, tick)
    require(np.array_equal(model.w, saved.w), "learning during test")
    coupled = True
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
            require(b["copy"] == [sub == 0 and prev == [key] for key in k.PORTS], "copy")
        last, prev = grid, r["sent"]
    require(np.array_equal(image, last) and prev == run["pending"] and counts == spikes, "checkpoint")
    data = phase_check.sensory("poisson", rows, run["tick"], source, (*final, None), lambda a,b: images[a,b], fan)
    return dict(blocked=changes, counts=counts, **data)


def motor_origin(root, study, archive):
    exe = tail_motor.verified(archive)
    prior = k.read(archive/"predictions.json")
    require(prior["manifest"] == study["reference"] and prior["build"] == tail_motor.receipt(archive)
            and prior["source"] == journal.fingerprint(Path(tail_motor.__file__))
            and prior["plan"] == journal.fingerprint(Path(__file__).with_name("H144.md")), "motor origin")
    return tail_motor.header(root/"start.nvm", study["parent"]["sha256"]), exe, prior["trials"]


def check_motors(root, state, run, rows):
    initial, exe, prior = state
    end = tail_motor.header(root/run["save"], run["after"])
    profile = lab.build.profile(run["arm"])
    report = tail_motor.check(initial, end, exe, rows, profile)
    archived = prior[run["part"] + (27 if run["arm"] == "quiet" else 0)]
    prediction = archived[profile]
    n = len(prediction["keys"])
    require(archived["cue"] == rows[0]["cue"] and 3 <= n <= SLOTS and
            report["keys"][:n] == prediction["keys"] and
            [[b["motor"] for b in r["net"]["bins"]] for r in rows[:n]] == prediction["spikes"],
            "motor prediction")
    return dict(predicted=n, **report)


def record_for(mode, i, run, rows):
    return dict(mode=mode, trial=i, source=journal.fingerprint(Path(__file__)),
                history=cue_replay.identity(run, rows), after=run["after"])


def collect(root, dest, mode, follow, motors):
    study = lab.build.verify(root)
    folder = root/"tests"
    require(not dest.resolve().is_relative_to(root.resolve()), "private target")
    dest.mkdir(exist_ok=True)
    if mode == "sensory":
        state = cue_sensors.initial(root, study)
    if mode == "motors":
        state = motor_origin(root, study, motors)
    with (folder/"journal.jsonl").open() as stream:
        for condition in lab.schedule():
            i = condition[2]
            while True:
                meta = k.read(folder/"meta.json")
                require(meta["study"] == journal.fingerprint(root/"study.json") and meta["protocol"] == "H145",
                        "recording changed")
                if len(meta["runs"]) > i:
                    break
                require(follow and not meta.get("completed"), "missing completed trial")
                time.sleep(2)
            run = meta["runs"][i]
            rows = [json.loads(stream.readline()) for _ in range(SLOTS)]
            validate(study, run, rows, condition)
            path = dest/f"{i}.json"
            record = record_for(mode, i, run, rows)
            if path.exists():
                old = k.read(path)
                require(all(old[v] == q for v, q in record.items()), "changed trial")
                continue
            if mode == "sensory":
                result = sensory(root, state, run, rows)
            elif mode == "motors":
                result = check_motors(root, state, run, rows)
            else:
                result = dict(peak=k.replay(root, "tests", study, dict(runs=[run]), [None]*(i*SLOTS)+rows))
            journal.store(path, dict(**record, **result))
            print(mode, i+1, run["arm"], flush=True)


def receipts(folder, mode, runs, rows):
    require(len(runs) == COUNT and len(rows) == COUNT*SLOTS, "incomplete study")
    data = []
    for i, run in enumerate(runs):
        report = k.read(folder/f"{i}.json")
        expected = record_for(mode, i, run, rows[i*SLOTS:(i+1)*SLOTS])
        require(all(report[v] == q for v, q in expected.items()), "changed history")
        data.append(report)
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("target", type=Path)
    cli.add_argument("mode", choices=("sensory", "motors", "replay"))
    cli.add_argument("--follow", action="store_true")
    cli.add_argument("--motors", type=Path)
    args = cli.parse_args()
    if args.mode == "motors" and (not args.motors or not (args.motors/"predictions.json").is_file()):
        cli.error("--motors needs the H144 motor comparison")
    collect(args.archive.resolve(), args.target.resolve(), args.mode, args.follow, args.motors)
