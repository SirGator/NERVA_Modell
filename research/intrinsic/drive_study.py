"""H139. A fixed motor projection from preview to last key, using the H136 guest."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import cue_study as lab, drive_build as build
from .cue_desk import name, BLANK
from .hundred import budget, process, sizes
from .terminal_audit import N, read

SOURCES = lab.SOURCES + ("drive_build.py", "drive_study.py", "H139.md")


def schedule():
    for index, arm in enumerate(build.ARMS):
        for ep, cue in enumerate(lab.CUES):
            yield arm, ep, index*len(lab.CUES)+ep, 14+int(arm == "quiet"), cue


def case(streams, root, study, condition, peak, log):
    device, _, take, tmp = streams
    folder = root/"tests"
    arm, ep, trial, task, cue = condition
    binary, old = build.program(arm), "start.nvm"
    previous = study["parent"]["last_action"]
    save = f"tests/states/{arm}-{ep}.nvm"
    before = journal.fingerprint(root/old)
    require(before == study["parent"]["sha256"] and journal.fingerprint(root/binary) == study["artifacts"][binary],
            "changed origin")
    guard = budget(folder, N, sizes(root/binary), peak)
    entry = dict(arm=arm, part=ep, first=trial*5, previous=previous, tick=build.START, binary=binary,
                 old=old, before=before, save=save, budget=guard)
    with process(root/binary, N, root/old, root/save, expected_tick=build.START) as (info, query):
        sample = Resources(info["pid"])
        device.log(dict(t=now(), origin="extern", type="restore", values=[trial, 0, task]))
        snapshot(device.stream, name=name(task))
        time.sleep(.55)
        device.log(dict(t=now(), origin="extern", type="handover", values=[trial, 0, "observe"]))
        for slot in range(5):
            obs = lab.turn(device, take, tmp, folder, query, previous, cue, slot, build.START+slot*32)
            row = dict(i=trial*5+slot, arm=arm, trial=trial, episode=ep, task=task, slot=slot, cue=cue,
                       **obs, system=sample.read())
            print(journal.compact(row), file=log, flush=True)
            previous = obs["sent"]
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save), info=info, count=5, pending=previous)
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
    meta = dict(protocol="H139", role="tests", created=time.time(), runs=[], iso=iso,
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
            print(*condition[:4], len(meta["runs"])*5, flush=True)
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
