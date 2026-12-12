"""H120. Record only complete GUI sessions on an isolated H114 lab copy."""
import argparse
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .exposure import filter_frame
from .hundred import budget, process, sizes
from .route_desk import BLANK, TASKS, name
from .route_build import MAGIC, N, read
from .terminal_study import ALLOWED, demonstration

ARMS = ("random", "shift", "strong", "frozen")
TESTS = ("random0", "shift0", "strong0", *ARMS)
TRAIN = (0, 1, 1, 0)*2
CHECK = (6, 7, 8, 9, 8, 9)


def schedule(test):
    for j, arm in enumerate(TESTS if test else ARMS):
        if test:
            for part, task in enumerate(CHECK):
                yield arm, part, [(j*6+part, part, task)]
        else:
            for part in range(2):
                yield arm, part, [(j*8+i, i, TRAIN[i]) for i in range(4*part, 4*part+4)]


def origin(root, arm, part, test, study, prior):
    profile = "shift" if arm == "frozen" else arm.removesuffix("0")
    binary = profile+("/hold" if test or arm == "frozen" else "/balanced")
    if (test and arm.endswith("0")) or (not test and part == 0):
        old = profile+"/start.nvm"
        return binary, old, study["artifacts"][old], [], 48
    source = read(root/"train/meta.json") if test else prior
    require(not test or source["completed"] and source["study"] == prior["study"], "unfinished training")
    run, = (r for r in source["runs"] if r["arm"] == arm and r["part"] == (1 if test else 0))
    return binary, run["save"], run["after"], run["pending"], run["tick"]+32*run["count"]


def prepare(root, state, section):
    study = read(root/"study.json")
    here = Path(__file__).parent
    require(study["study"] == "H120" and study["magic"] == MAGIC and
            study["plan"] == journal.fingerprint(here/"H120.md") and
            study["builder"] == journal.fingerprint(here/"route_build.py"), "different model")
    for p, digest in study["artifacts"].items():
        require(journal.fingerprint(root/p) == digest, "changed model or start")
    setups = [root.parent/p/"setup/meta.json" for p in ("H105", "H108")] + [root/"setup/meta.json"]
    iso = (state/"iso.sha256").read_text().split()[0]
    require(read(setups[-1])["completed"] and read(setups[-1])["protocol"] == "H120", "unfinished setup")
    require(all(read(p)["iso"] == iso for p in setups) and
            [e["task"] for p in setups for e in read(p)["entries"]] == list(TASKS), "guest or task set")
    return study, dict(protocol="H120", role=section, runs=[], created=time.time(), iso=iso,
                       setup=[journal.fingerprint(p) for p in setups], study=journal.fingerprint(root/"study.json"),
                       sources={p: journal.fingerprint(here/p) for p in ("route_study.py", "H120.md",
                                "route_build.py", "exposure.py", "hundred.py", "route_desk.py", "terminal_study.py")})


def capture_turn(device, take, tmp, folder, model, previous, observe, task, slot, tick):
    raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
    t = take(raw)
    filter_frame(raw, filtered)
    net = model(filtered, previous)
    decided = now()
    keys = net["keys"]
    require(len(keys) <= 1 and set(keys) <= ALLOWED and net["neurons"] == N+12346 and
            net["synapses"] == N*52+14848 and len(net["bins"]) == len(net["visual_trace"]) == 32 and
            net["start"] == tick*10000+1 and net["end"] == (tick+32)*10000, "invalid response")
    sent = keys if observe == "own" else []
    external = demonstration(task, slot) if observe == "observe" else []
    if sent:
        device.tap(sent, "neuronal", .045)
    if external:
        device.tap(external, "demo", .055)
    released = now()
    image = journal.save_frame(folder, raw)
    sensor = journal.save_frame(folder, filtered)
    time.sleep(.48 if "ret" in (sent or external) else .20)
    captured = take(raw)
    return dict(role=observe, t=t, decided=decided, released=released, executed=previous,
                sent=sent, external=external, net=net, image=image, sensor=sensor,
                after=journal.save_frame(folder, raw), captured=captured)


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
