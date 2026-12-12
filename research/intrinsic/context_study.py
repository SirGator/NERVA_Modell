"""H149. Continuous passive lessons and independent held tests on a real Debian desktop."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import context_build as build, dendrite, tail_study
from .context_desk import name, BLANK
from .hundred import budget, process, sizes
from .terminal_audit import N, PORTS, read
from .exposure import filter_frame
from .trace_study import demonstration

SLOTS = 6
ARMS = tuple(a+"-"+order for a in dendrite.ARMS for order in ("ABBA","BAAB"))
SOURCES = tail_study.SOURCES + ("context_build.py","context_study.py","context_desk.py",
                                "dendrite.py","../examples/hundred/dendrite.rs","H148.md","H149.md")
AFTER = build.START+16*SLOTS*32


def lessons(arm):
    mode, order = arm.split("-")
    require(arm in ARMS, "branch")
    for pos,(task,letter,_) in enumerate(dendrite.schedule(mode)):
        if order == "BAAB":
            task = 29-task
        again = dict(matched=task == 14, crossed=task == 15, mixed=pos%4 < 2)[mode]
        yield task, [letter], again


def tests():
    for first, cues in ((14, ("b","k","w","x","h","")), (16, "wx"), (18, "wx")):
        for cue in cues:
            for task in (first,first+1):
                yield task, list(cue), False


def schedule(phase):
    require(phase in ("train","tests"), "phase")
    for arm in ARMS:
        if phase == "train":
            yield arm, 0, list(lessons(arm))
        else:
            for i, cond in enumerate(tests()):
                yield arm, i, [cond]


def teacher(cue, again, slot):
    return demonstration(cue,slot-2 if again and slot >= 2 else slot)


def turn(device, take, tmp, folder, model, previous, external, own, tick):
    raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
    start = take(raw)
    filter_frame(raw,filtered)
    net = model(filtered, previous)
    decided = now()
    keys = net["keys"]
    require(len(keys) <= 1 and set(keys) <= set(PORTS) and (net["neurons"],net["synapses"]) == build.SHAPE
            and len(net["bins"]) == len(net["visual_trace"]) == 32 and
            net["start"]==tick*10000+1 and net["end"]==(tick+32)*10000 and not (external and own),
            "invalid response or gate")
    sent = keys if own else []
    if sent:
        device.tap(sent,"neuronal",.045)
    if external:
        device.tap(external,"demo",.055)
    released = now()
    image = journal.save_frame(folder,raw)
    sensor = journal.save_frame(folder,filtered)
    time.sleep(.48 if "ret" in sent else .20)
    captured = take(raw)
    return dict(role="own" if own else "observe",t=start,decided=decided,released=released,
                executed=previous,sent=sent,external=external,net=net,image=image,sensor=sensor,
                after=journal.save_frame(folder,raw),captured=captured)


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
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = root/"setup/meta.json"
    initial = read(setup)
    require(initial["iso"] == iso and initial["completed"] and initial["protocol"] == "H149", "guest")
    require(shutil.disk_usage(root).free > (16 << 30), "checkpoint and video storage")
    here = Path(__file__).parent
    meta = dict(protocol="H149", role=phase, created=time.time(), runs=[], iso=iso,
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
