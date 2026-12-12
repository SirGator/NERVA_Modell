"""H141. Use the unchanged H139 executable to measure responses after physical cue removal."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import cue_study as lab, drive_build as build, drive_study
from .cue_desk import name, BLANK
from .hundred import budget, process, sizes
from .terminal_audit import N, read

WINDOWS = 6
ARMS = ("damped", "quiet")
SOURCES = drive_study.SOURCES + ("trace_study.py", "H141.md", "H142.md")
BINARY = "damped/hold"


def schedule():
    for index, arm in enumerate(ARMS):
        for ep, cue in enumerate(lab.CUES):
            yield arm, ep, index*len(lab.CUES)+ep, 14+index, cue


def reference(root):
    src = root.parent/"H139"
    study = build.verify(src)
    record = read(src/"tests/audit.json")
    require(record["replayed"] and record["manifest_sha256"] == journal.fingerprint(src/"tests/meta.json")
            and read(src/"tests/meta.json")["setup"] == journal.fingerprint(src.parent/"H136/setup/meta.json"),
            "incomplete H139")
    return dict(study="H141", parent=study["parent"], dims=study["dims"], gain=study["gain"],
                reference=record["manifest_sha256"], records={"damped": study["records"]["damped"]},
                artifacts={p: study["artifacts"][p] for p in (BINARY, "start.nvm")},
                plan=journal.fingerprint(Path(__file__).with_name("H141.md")),
                builder=journal.fingerprint(Path(__file__)))


def verify(root):
    study = read(root/"study.json")
    require(study == reference(root) and all(journal.fingerprint(root/p) == digest
            for p, digest in study["artifacts"].items()), "changed source, state or executable")
    return study


def prepare(root):
    require(not (root/"study.json").exists(), "preserve study")
    study = reference(root)
    for path in study["artifacts"]:
        target = root/path
        require(not target.exists(), "preserve artifact")
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(root.parent/"H139"/path, target)
    journal.store(root/"study.json", study)
    verify(root)


def demonstration(cue, slot):
    if slot == 0:
        return cue
    return ["backspace"] if cue and slot == 1 else []


def case(streams, root, study, condition, peak, log):
    device, _, take, tmp = streams
    folder = root/"tests"
    arm, ep, trial, task, cue = condition
    previous = study["parent"]["last_action"]
    save = f"tests/states/{arm}-{ep}.nvm"
    before = journal.fingerprint(root/"start.nvm")
    require(before == study["parent"]["sha256"] and journal.fingerprint(root/BINARY) == study["artifacts"][BINARY],
            "changed origin")
    guard = budget(folder, N, sizes(root/BINARY), peak)
    entry = dict(arm=arm, part=ep, first=trial*WINDOWS, previous=previous, tick=build.START, binary=BINARY,
                 old="start.nvm", before=before, save=save, budget=guard)
    with process(root/BINARY, N, root/"start.nvm", root/save, expected_tick=build.START) as (info, query):
        sample = Resources(info["pid"])
        device.log(dict(t=now(), origin="extern", type="restore", values=[trial, 0, task]))
        snapshot(device.stream, name=name(task))
        time.sleep(.55)
        device.log(dict(t=now(), origin="extern", type="handover", values=[trial, 0, "observe"]))
        for slot in range(WINDOWS):
            # The physical interface sees only the current screen and previously sent own keys.
            gate = 0 if slot < 2 else slot
            obs = lab.turn(device, take, tmp, folder, query, previous, demonstration(cue, slot),
                           gate, build.START+slot*32)
            row = dict(i=trial*WINDOWS+slot, arm=arm, trial=trial, episode=ep, task=task, slot=slot, cue=cue,
                       **obs, system=sample.read())
            print(journal.compact(row), file=log, flush=True)
            previous = obs["sent"]
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save), info=info, count=WINDOWS, pending=previous)
    return entry


def run(guest, root):
    study = verify(root)
    folder = root/"tests"
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = root.parent/"H136/setup/meta.json"
    initial = read(setup)
    require(initial["iso"] == iso and initial["completed"] and initial["protocol"] == "H136", "guest")
    require(shutil.disk_usage(root).free > (16 << 30), "checkpoint and video storage")
    here = Path(__file__).parent
    meta = dict(protocol="H141", role="tests", created=time.time(), runs=[], iso=iso,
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
    cli.add_argument("--prepare", action="store_true")
    args = cli.parse_args()
    if args.prepare:
        prepare(args.archive.resolve())
    else:
        run(args.guest.resolve(), args.archive.resolve())
