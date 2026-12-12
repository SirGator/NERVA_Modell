"""H105. External lab only. The model receives pixels and the last own physical key."""
import argparse
import json
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .exposure import filter_frame
from .hundred import budget, process, sizes
from .terminal_build import N
from .terminal_desk import BLANK, TASKS, name

ARMS = ("free", "watch", "fixed")
STUDY = (0, 1, 1, 0)*3
ALLOWED = {*"abcdefghijklmnopqrstuvwxyz", "spc", "ret", "backspace"}


def sessions(test):
    for a, arm in enumerate(("base", *ARMS) if test else ARMS):
        for part in range(4 if test else 2):
            if test:
                yield arm, part, [(4*a+part, part, 2+part, 8)]
            else:
                yield arm, part, [(12*a+i, i, STUDY[i], 16) for i in range(6*part, 6*part+6)]


def demonstration(task, slot):
    """External teaching device, disconnected in all independent tests."""
    sequence = (("l", "s", "ret"), ("p", "w", "d", "ret"))[task]
    return [sequence[slot]] if slot < len(sequence) else []


def origin(root, arm, test, part, meta, study):
    if (not test and not part) or arm == "base":
        return "start.nvm", study["artifacts"]["start.nvm"], [], 48
    if test:
        trained = json.loads((root/"train/meta.json").read_text())
        require(trained["study"] == meta["study"] and trained["completed"] > 0, "unfinished training")
        run, = (r for r in trained["runs"] if r["arm"] == arm and r["part"] == 1)
    else:
        run = meta["runs"][-1]
        require(run["arm"] == arm and run["part"] == 0, "wrong midpoint")
    return run["save"], run["after"], run["pending"], run["tick"] + 32*run["count"]


def run(state, root, section):
    os.umask(0o077)
    test = section == "tests"
    folder = root/section
    study = json.loads((root/"study.json").read_text())
    reference = json.loads((root/"reference.json").read_text())
    setup = json.loads((root/"setup/meta.json").read_text())
    require(reference["ticks"] == 96 and reference["identical_bytes"] == 44*N and
            reference["study"] == journal.fingerprint(root/"study.json") and
            reference["setup"] == journal.fingerprint(root/"setup/meta.json"), "reference check")
    require([e["task"] for e in setup["entries"]] == list(TASKS) and
            setup["iso"] == (state/"iso.sha256").read_text().split()[0], "setup changed")
    for k, digest in study["artifacts"].items():
        require(journal.fingerprint(root/k) == digest, "artifact changed")
    meta = dict(protocol="H105", role=section, runs=[], created=time.time(), iso=setup["iso"],
                setup=reference["setup"], study=reference["study"], sources={k: journal.fingerprint(
                    Path(__file__).parent/k) for k in ("terminal_study.py", "H105.md", "exposure.py",
                                                      "hundred.py", "terminal_desk.py")})
    peak = i = 0
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp), \
            (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, state, training=False))
        journal.store(folder/"meta.json", meta)
        raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
        for arm, part, schedule in sessions(test):
            binary = "fixed" if test or arm == "fixed" else "keys"
            old, before, previous, tick = origin(root, arm, test, part, meta, study)
            require(journal.fingerprint(root/old) == before, "invalid parent")
            save = f"{section}/states/{arm}-{part}.nvm"
            guard = budget(folder, N, sizes(root/binary), peak)
            entry = dict(arm=arm, part=part, first=i, previous=previous, tick=tick, old=old,
                         save=save, before=before, binary=binary, budget=guard)
            with process(root/binary, N, root/old, root/save, expected_tick=tick) as (info, query):
                sample = Resources(info["pid"])
                for trial, episode, task, length in schedule:
                    for slot in range(length):
                        observe = not test and arm != "free" and slot < 6
                        role = "observe" if observe else "own"
                        if slot == 0 or (not test and slot == 6):
                            device.log(dict(t=now(), origin="extern", type="restore", values=[trial, slot, task]))
                            snapshot(device.stream, name=name(task))
                            time.sleep(.55)
                            device.log(dict(t=now(), origin="extern", type="handover", values=[trial, slot, role]))
                        t = take(raw)
                        filter_frame(raw, filtered)
                        net = query(filtered, previous)
                        decided = now()
                        keys = net["keys"]
                        require(len(keys) <= 1 and set(keys) <= ALLOWED and net["neurons"] == N+314 and
                                net["synapses"] == N*5+29*384 and len(net["bins"]) == 32 and
                                net["start"] == tick*10000+1 and net["end"] == (tick+32)*10000, "invalid output")
                        sent = [] if observe else keys
                        external = demonstration(task, slot) if observe else []
                        if sent:
                            device.tap(sent, "neuronal", .045)
                        if external:
                            device.tap(external, "demo", .055)
                        released = now()
                        tick += 32
                        image = journal.save_frame(folder, raw)
                        sensor = journal.save_frame(folder, filtered)
                        time.sleep(.48 if "ret" in (sent or external) else .20)
                        captured = take(raw)
                        row = dict(i=i, arm=arm, trial=trial, episode=episode, task=task, slot=slot,
                                   role=role, t=t, decided=decided, released=released,
                                   executed=previous, sent=sent, external=external, net=net,
                                   image=image, sensor=sensor, after=journal.save_frame(folder, raw),
                                   captured=captured, system=sample.read())
                        print(journal.compact(row), file=log, flush=True)
                        previous = sent
                        i += 1
                    print(arm, episode, task, tick, i, flush=True)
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
