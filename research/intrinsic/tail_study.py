"""H145. Physical cue removal with a decaying local projection in an isolated guest."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import cue_study as lab, tail_build as build, trace_study
from .cue_desk import name, BLANK
from .hundred import budget, process, sizes
from .terminal_audit import N, PORTS, read
from .exposure import filter_frame
from .trace_study import demonstration

WINDOWS = 6
ARMS = build.ARMS
SOURCES = trace_study.SOURCES + ("tail_build.py", "tail_study.py", "H144.md", "H145.md",
                                "tail_motor.py", "../examples/tail_motor.rs")


def schedule():
    for index, arm in enumerate(ARMS):
        for ep, cue in enumerate(lab.CUES):
            yield arm, ep, index*len(lab.CUES)+ep, 14+int(arm == "quiet"), cue


def turn(device, take, tmp, folder, model, previous, cue, slot, tick):
    raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
    start = take(raw)
    filter_frame(raw,filtered)
    net = model(filtered, previous)
    decided = now()
    keys = net["keys"]
    require(len(keys) <= 1 and set(keys) <= set(PORTS) and (net["neurons"],net["synapses"]) == build.SHAPE
            and len(net["bins"]) == len(net["visual_trace"]) == 32 and
            net["start"]==tick*10000+1 and net["end"]==(tick+32)*10000, "invalid response")
    sent, external = (keys,[]) if slot else ([],cue)
    if sent:
        device.tap(sent,"neuronal",.045)
    if external:
        device.tap(external,"demo",.055)
    released = now()
    image = journal.save_frame(folder,raw)
    sensor = journal.save_frame(folder,filtered)
    time.sleep(.48 if "ret" in sent else .20)
    captured = take(raw)
    return dict(role="own" if slot else "observe",t=start,decided=decided,released=released,
                executed=previous,sent=sent,external=external,net=net,image=image,sensor=sensor,
                after=journal.save_frame(folder,raw),captured=captured)


def case(streams, root, study, condition, peak, log):
    device, _, take, tmp = streams
    folder = root/"tests"
    arm, ep, trial, task, cue = condition
    binary = build.program(arm)
    previous = study["parent"]["last_action"]
    save = f"tests/states/{arm}-{ep}.nvm"
    before = journal.fingerprint(root/"start.nvm")
    require(before == study["parent"]["sha256"] and journal.fingerprint(root/binary) == study["artifacts"][binary],
            "changed origin")
    guard = budget(folder, N, sizes(root/binary), peak)
    entry = dict(arm=arm, part=ep, first=trial*WINDOWS, previous=previous, tick=build.START, binary=binary,
                 old="start.nvm", before=before, save=save, budget=guard)
    with process(root/binary, N, root/"start.nvm", root/save, expected_tick=build.START) as (info, query):
        sample = Resources(info["pid"])
        device.log(dict(t=now(), origin="extern", type="restore", values=[trial, 0, task]))
        snapshot(device.stream, name=name(task))
        time.sleep(.55)
        device.log(dict(t=now(), origin="extern", type="handover", values=[trial, 0, "observe"]))
        for slot in range(WINDOWS):
            # The physical interface sees only the current screen and previously sent own keys.
            gate = 0 if slot < 2 else slot
            obs = turn(device, take, tmp, folder, query, previous, demonstration(cue, slot),
                           gate, build.START+slot*32)
            row = dict(i=trial*WINDOWS+slot, arm=arm, trial=trial, episode=ep, task=task, slot=slot, cue=cue,
                       **obs, system=sample.read())
            print(journal.compact(row), file=log, flush=True)
            previous = obs["sent"]
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save), info=info, count=WINDOWS, pending=previous)
    return entry


def run(guest, root):
    study = build.verify(root)
    folder = root/"tests"
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = root.parent/"H136/setup/meta.json"
    initial = read(setup)
    require(initial["iso"] == iso and initial["completed"] and initial["protocol"] == "H136", "guest")
    require(shutil.disk_usage(root).free > (16 << 30), "checkpoint and video storage")
    here = Path(__file__).parent
    meta = dict(protocol="H145", role="tests", created=time.time(), runs=[], iso=iso,
                study=journal.fingerprint(root/"study.json"), setup=journal.fingerprint(setup),
                sources={p: journal.fingerprint(here/p) for p in SOURCES})
    peak = 0
    with bench.record(guest, folder, BLANK) as streams, (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device, camera, _, _ = streams
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, guest, training=False))
        journal.store(folder/"meta.json", meta)
        for condition in schedule():
            entry = case(streams, root, study, condition, peak, log)
            peak = max(peak, entry["info"]["peak"])
            meta["runs"].append(entry)
            journal.store(folder/"meta.json", meta)
            print(*condition[:4], len(meta["runs"])*WINDOWS, flush=True)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    run(args.guest.resolve(), args.archive.resolve())
