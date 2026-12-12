"""H124. Continue a trained H120 network on the same isolated guest."""
import argparse
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .hundred import budget, process, sizes
from .route_desk import BLANK, TASKS, name
from .regulate_build import RATES, N, START, read
from .route_study import capture_turn, TRAIN, CHECK

ARMS = ("baseline", "medium", "fast")


def schedule(test):
    for j, arm in enumerate(ARMS):
        if test:
            for part, task in enumerate(CHECK):
                yield arm, part, [(j*6+part, part, task)]
        else:
            for part in range(2):
                yield arm, part, [(j*8+i, i, TRAIN[i]) for i in range(4*part, 4*part+4)]


def origin(root, arm, part, test, study, prior):
    binary = arm+("/hold" if test else "/balanced")
    if not test and part == 0:
        return binary, "start.nvm", study["parent"]["sha256"], study["parent"]["last_action"], START
    source = read(root/"train/meta.json") if test else prior
    require(not test or source["completed"] and source["study"] == prior["study"], "unfinished training")
    run, = (r for r in source["runs"] if r["arm"] == arm and r["part"] == (1 if test else 0))
    return binary, run["save"], run["after"], run["pending"], run["tick"]+32*run["count"]


def prepare(root, state, section):
    study = read(root/"study.json")
    here = Path(__file__).parent
    require(study["study"] == "H124" and study["rates"] == RATES and
            study["plan"] == journal.fingerprint(here/"H124.md") and
            study["builder"] == journal.fingerprint(here/"regulate_build.py"), "different model")
    for p, digest in study["artifacts"].items():
        require(journal.fingerprint(root/p) == digest, "changed model or start")
    setups = [root.parent/p/"setup/meta.json" for p in ("H105", "H108")] + [root.parent/"H120/setup/meta.json"]
    iso = (state/"iso.sha256").read_text().split()[0]
    require(read(setups[-1])["completed"] and read(setups[-1])["protocol"] == "H120", "unfinished setup")
    require(all(read(p)["iso"] == iso for p in setups) and
            [e["task"] for p in setups for e in read(p)["entries"]] == list(TASKS), "guest or task set")
    return study, dict(protocol="H124", role=section, runs=[], created=time.time(), iso=iso,
                       setup=[journal.fingerprint(p) for p in setups], study=journal.fingerprint(root/"study.json"),
                       sources={p: journal.fingerprint(here/p) for p in ("route_study.py", "regulate_study.py", "H124.md",
                                "regulate_build.py", "exposure.py", "hundred.py", "route_desk.py", "terminal_study.py")})


def run(state, root, section):
    os.umask(0o077)
    test = section == "tests"
    study, meta = prepare(root, state, section)
    folder = root/section
    peak = i = 0
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, state, training=False))
        journal.store(folder/"meta.json", meta)
        for arm, part, group in schedule(test):
            binary, old, before, previous, tick = origin(root, arm, part, test, study, meta)
            save = f"{section}/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old) == before, "invalid start")
            guard = budget(folder, N, sizes(root/binary), peak)
            entry = dict(arm=arm, part=part, first=i, previous=previous, tick=tick, old=old,
                         save=save, before=before, binary=binary, budget=guard)
            with process(root/binary, N, root/old, root/save, expected_tick=tick) as (info, query):
                sample = Resources(info["pid"])
                for trial, episode, task in group:
                    onset = test and episode >= 4
                    for slot in range(9 if test else 16):
                        role = ("preview" if test and slot == 0 else
                                "observe" if not test and slot < 6 else "own")
                        if slot == 0 or (not test and slot == 6) or (onset and slot == 1):
                            target = -1 if onset and slot == 0 else task
                            device.log(dict(t=now(), origin="extern", type="restore", values=[trial, slot, target]))
                            snapshot(device.stream, name=BLANK if target == -1 else name(target))
                            time.sleep(.55)
                            device.log(dict(t=now(), origin="extern", type="handover", values=[trial, slot, role]))
                        obs = capture_turn(device, take, tmp, folder, query, previous, role, task, slot, tick)
                        row = dict(i=i, arm=arm, trial=trial, episode=episode, task=task, slot=slot,
                                   **obs, system=sample.read())
                        print(journal.compact(row), file=log, flush=True)
                        tick += 32
                        previous = row["sent"]
                        i += 1
                    print(arm, episode, task, tick, i, flush=True)
            require(info["peak"] < guard["reserve"], "unexpected memory usage")
            peak = max(peak, info["peak"])
            entry.update(after=journal.fingerprint(root/save), info=info, count=i-entry["first"], pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json", meta)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("root", type=Path)
    cli.add_argument("section", choices=("train", "tests"))
    args = cli.parse_args()
    run(args.guest.resolve(), args.root.resolve(), args.section)
