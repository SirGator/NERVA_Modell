"""H141. Replay each sealed trial, plus independent checks of sensory and motor paths."""
import argparse
import json
import os
from pathlib import Path
import time

from observatory import journal
from .audit import require
from . import cue_replay, cue_sensors, drive_motor, drive_replay
from . import local_motor, terminal_audit as k, trace_study as lab

SLOTS = lab.WINDOWS
COUNT = len(list(lab.schedule()))


def validate(study, run, rows, condition):
    arm, ep, trial, task, cue = condition
    require((run["first"], run["arm"], run["part"], run["count"], run["binary"], run["old"],
             run["before"], run["tick"], run["save"], run["previous"]) ==
            (trial*SLOTS, arm, ep, SLOTS, lab.BINARY, "start.nvm", study["parent"]["sha256"], lab.build.START,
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


def motor_origin(root, study, archive):
    builds = drive_motor.build(archive)
    prior = k.read(archive/"H139.json")
    require(prior["manifest"] == study["reference"] and prior["build"] == builds, "reference motors")
    parent = study["parent"]
    return local_motor.motors(root/"start.nvm", parent["sha256"], lab.build.START, k.N)


def check_motors(root, archive, state, run, rows):
    end = local_motor.motors(root/run["save"], run["after"], run["tick"]+32*SLOTS, k.N)
    report = local_motor.replay(archive/"half", run, rows, state, end, False, True)
    # The helper's historical command-lesson label does not apply to cue trials.
    return dict(coupled=[w["keys"]["coupled"] for w in report], muted=[w["keys"]["muted"] for w in report])


def record_for(mode, i, run, rows):
    return dict(mode=mode, trial=i, source=journal.fingerprint(Path(__file__)),
                history=cue_replay.identity(run, rows), after=run["after"])


def collect(root, dest, mode, follow, motors):
    study = lab.verify(root)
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
                require(meta["study"] == journal.fingerprint(root/"study.json") and meta["protocol"] == "H141",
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
                result = drive_replay.sensory(root, state, run, rows)
            elif mode == "motors":
                result = check_motors(root, motors, state, run, rows)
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
    if args.mode == "motors" and (not args.motors or not (args.motors/"H139.json").is_file()):
        cli.error("--motors needs the H138 and H139 motor reference directory")
    collect(args.archive.resolve(), args.target.resolve(), args.mode, args.follow, args.motors)
