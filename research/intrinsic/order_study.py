"""H156. Continuous passive lessons and independent held tests on a real Debian desktop."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import order_build as build, dendrite, context_study as parent, order_setup
from .order_desk import name, BLANK
from .hundred import budget, process, sizes
from .terminal_audit import N, PORTS, read
from .context_study import teacher, turn, SLOTS, AFTER

# The frame filter, physical ports and turn timing are unchanged from H149.
ARMS = dendrite.ARMS
SOURCES = parent.SOURCES + ("order_build.py","order_study.py","order_desk.py",
                            "ordered_fields.py","order_setup.py","order_probe.py","../examples/hundred/ordered.rs","H155.md","H156.md")


def lessons(arm):
    for task,letter,again in dendrite.schedule(arm):
        yield task+6, [letter], again


def tests():
    for first in range(20,30,2):
        for cue in "wx":
            for task in (first,first+1):
                yield task, [cue], False


def schedule(phase):
    require(phase in ("train","tests"), "phase")
    for arm in ARMS:
        if phase == "train":
            yield arm, 0, list(lessons(arm))
        else:
            for i, cond in enumerate(tests()):
                yield arm, i, [cond]


def origin(root, study, phase, arm):
    if phase == "train":
        return "start.nvm", study["parent"]["sha256"], build.START, study["parent"]["last_action"], "balanced"
    prev = read(root/"train/meta.json")
    saved = prev["runs"][ARMS.index(arm)]
    require(prev.get("completed") and prev["study"] == journal.fingerprint(root/"study.json")
            and saved["arm"] == arm and saved["count"] == 96 and not saved["pending"]
            and saved["save"] == f"train/states/{arm}-0.nvm", "unverified lesson")
    return saved["save"], saved["after"], AFTER, [], "hold"


def case(streams, folder, study, condition, first, peak, log):
    device, _, take, tmp = streams
    root, phase = folder.parent, folder.name
    arm, part, sequence = condition
    old, before, tick, previous, binary = origin(root,study,phase,arm)
    save = f"{phase}/states/{arm}-{part}.nvm"
    require(journal.fingerprint(root/old) == before and journal.fingerprint(root/binary) == study["artifacts"][binary],
            "changed origin")
    guard = budget(folder, N, sizes(root/binary), peak)
    entry = dict(arm=arm, part=part, first=first, previous=previous, tick=tick, binary=binary,
                 old=old, before=before, save=save, budget=guard)
    with process(root/binary, N, root/old, root/save, expected_tick=tick) as (info, query):
        sample = Resources(info["pid"])
        for j,(task,cue,again) in enumerate(sequence):
            trial = first//SLOTS+j
            device.log(dict(t=now(), origin="extern", type="restore", values=[trial,0,task]))
            snapshot(device.stream, name=name(task))
            time.sleep(.55)
            device.log(dict(t=now(), origin="extern", type="handover", values=[trial,0,"observe"]))
            for slot in range(SLOTS):
                external = teacher(cue,again,slot)
                own = phase == "tests" and slot >= 2
                obs = turn(device,take,tmp,folder,query,previous,external,own,tick)
                row = dict(i=trial*SLOTS+slot,arm=arm,trial=trial,episode=part+j,task=task,slot=slot,cue=cue,
                           **obs,system=sample.read())
                print(journal.compact(row),file=log,flush=True)
                previous = obs["sent"]
                tick += 32
            print(arm, trial, task, cue, tick, flush=True)
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save), info=info, count=SLOTS*len(sequence), pending=previous)
    return entry


def run(guest, root, phase):
    study = build.verify(root)
    order_setup.sealed(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = root/"setup/meta.json"
    initial = read(setup)
    require(initial["iso"] == iso and initial["completed"] and initial["protocol"] == "H156", "guest")
    require(shutil.disk_usage(root).free > (16 << 30), "checkpoint and video storage")
    here = Path(__file__).parent
    meta = dict(protocol="H156", role=phase, created=time.time(), runs=[], iso=iso,
                comparison=journal.fingerprint(root/"comparison.json"),
                study=journal.fingerprint(root/"study.json"), setup=journal.fingerprint(setup),
                sources={p:journal.fingerprint(here/p) for p in SOURCES})
    if phase == "tests":
        meta["lessons"] = journal.fingerprint(root/"train/meta.json")
    peak = first = 0
    with bench.record(guest, folder, BLANK) as streams, (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device, camera, _, _ = streams
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, guest, training=False))
        journal.store(folder/"meta.json", meta)
        for condition in schedule(phase):
            entry = case(streams,folder,study,condition,first,peak,log)
            peak = max(peak,entry["info"]["peak"])
            first += entry["count"]
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
    meta.update(completed=time.time(), hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    args = cli.parse_args()
    run(args.guest.resolve(),args.archive.resolve(),args.phase)
