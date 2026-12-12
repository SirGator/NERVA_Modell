"""H128. Keep the screen, action copy and decoder unchanged across four continuations."""
import argparse
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .binding_desk import name, BLANK
from .binding_prepare import START, BINS, verify
from .hundred import budget, process, sizes
from .route_study import capture_turn
from .terminal_audit import N, read

TRAIN = ("aligned", "crossed", "fixed", "fixed_cross")
TEST = ("start", *(a+str(n) for a in TRAIN for n in (8, 16)))
TASKS = (8, 9, 10, 11)
BLOCK = (8, 9, 9, 8)*4


def schedule(test):
    for j, arm in enumerate(TEST if test else TRAIN):
        if test:
            for part, task in enumerate(TASKS):
                yield arm, part, [(4*j+part, part, task)]
        else:
            for part in range(2):
                yield arm, part, [(16*j+ep, ep, BLOCK[ep]) for ep in range(8*part, 8*part+8)]


def origin(root, arm, part, test, study, meta):
    binary = BINS[1] if test or arm.startswith("fixed") else BINS[0]
    if (arm == "start" if test else part == 0):
        parent = study["parent"]
        return binary, "start.nvm", parent["sha256"], parent["last_action"], START
    if test:
        source = read(root/"train/meta.json")
        require(source["completed"] and source["study"] == journal.fingerprint(root/"study.json"), "training")
        prev_arm, prev_part = next((a, p) for a in TRAIN for p in (0, 1) if arm == a+str((p+1)*8))
    else:
        source, prev_arm, prev_part = meta, arm, part-1
    run, = (r for r in source["runs"] if (r["arm"], r["part"]) == (prev_arm, prev_part))
    return binary, run["save"], run["after"], run["pending"], run["tick"]+32*run["count"]


def run(guest, root, phase):
    test = phase == "tests"
    study = verify(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = read(root/"setup/meta.json")
    require(setup["iso"] == iso and setup["completed"] and setup["protocol"] == "H128", "guest")
    here = Path(__file__).parent
    meta = dict(protocol="H128", role=phase, created=time.time(), runs=[], iso=iso,
                study=journal.fingerprint(root/"study.json"), setup=study["setup"],
                sources={p: journal.fingerprint(here/p) for p in ("binding_study.py", "route_study.py",
                         "exposure.py", "hundred.py", "terminal_study.py")})
    peak = i = 0
    with bench.record(guest, folder, BLANK) as (device, camera, take, tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, guest, training=False))
        journal.store(folder/"meta.json", meta)
        for arm, part, group in schedule(test):
            binary, old, before, previous, tick = origin(root, arm, part, test, study, meta)
            save = f"{phase}/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old) == before, "invalid origin")
            guard = budget(folder, N, sizes(root/binary), peak)
            entry = dict(arm=arm, part=part, first=i, previous=previous, tick=tick, old=old,
                         save=save, before=before, binary=binary, budget=guard)
            with process(root/binary, N, root/old, root/save, expected_tick=tick) as (info, query):
                sample = Resources(info["pid"])
                for trial, episode, task in group:
                    for slot in range(17 if test else 16):
                        role = ("preview" if test and slot == 0 else
                                "observe" if not test and slot < 6 else "own")
                        if slot == 0 or (not test and slot == 6):
                            device.log(dict(t=now(), origin="extern", type="restore", values=[trial, slot, task]))
                            snapshot(device.stream, name=name(task))
                            time.sleep(.55)
                            device.log(dict(t=now(), origin="extern", type="handover", values=[trial, slot, role]))
                        # The observed key sequence only affects the physical lab keyboard.
                        # capture_turn passes exactly the filtered image and last own key to query.
                        demo = ((task % 2) ^ int(arm in ("crossed", "fixed_cross"))) if role == "observe" else -1
                        obs = capture_turn(device, take, tmp, folder, query, previous, role, demo, slot, tick)
                        row = dict(i=i, arm=arm, trial=trial, episode=episode, task=task, demo_task=demo,
                                   slot=slot, **obs, system=sample.read())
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
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("root", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    args = cli.parse_args()
    run(args.guest.resolve(), args.root.resolve(), args.phase)
