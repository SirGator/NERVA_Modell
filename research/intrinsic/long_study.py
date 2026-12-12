"""H108. Paired H105 continuations and active channel-balanced wiring."""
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
from .long_desk import BLANK, TASKS, name
from .terminal_build import N
from .terminal_scale import read
from .terminal_study import ALLOWED, demonstration

CONDITIONS = ("watch", "fixed", "balanced", "hold")
TESTS = ("base", "initial", *(f"{a}{n}" for n in (12, 24) for a in CONDITIONS))
SCHEDULE = (0, 1, 1, 0)*6


def sessions(section):
    if section == "tests":
        for j, arm in enumerate(TESTS):
            for part in range(6):
                yield arm, part, [(j*6+part, part, part+2, 8)]
        return
    offset = 12 if section == "classic" else 0
    arms = CONDITIONS[:2] if offset else CONDITIONS[2:]
    for j, arm in enumerate(arms):
        for part in range(offset//6, 4):
            yield arm, part, [(j*(24-offset)+ep-offset, ep, SCHEDULE[ep], 16)
                              for ep in range(part*6, part*6+6)]


def engine(arm, testing):
    if arm.startswith(("watch", "fixed", "base")):
        return "H105/fixed" if testing or arm == "fixed" else "H105/keys"
    return "H108/hold" if testing or arm == "hold" else "H108/balanced"


def origin(root, section, arm, part, done):
    if section == "tests" and arm not in ("base", "initial"):
        arm, part = arm[:-2], int(arm[-2:])//6
    if not part or arm in ("base", "initial"):
        family = "H105" if arm == "base" else "H108"
        start = read(root.parent/family/"study.json")["artifacts"]["start.nvm"]
        return family+"/start.nvm", start, [], 48
    family = ("H105/train" if part<=2 else "H108/classic") if arm in CONDITIONS[:2] else "H108/balance"
    if family == "H108/"+section:
        parent = done
    else:
        phase = read(root.parent/family/"meta.json")
        require(phase.get("completed"), "incomplete parent")
        parent = phase["runs"]
    run, = (r for r in parent if r["arm"] == arm and r["part"] == part-1)
    prefix = "H105/" if family == "H105/train" else ""
    return prefix+run["save"], run["after"], run["pending"], run["tick"]+32*run["count"]


def prepare(state, root, section):
    classic = root.parent/"H105"
    train = classic/"train"
    original, alternate = read(classic/"study.json"), read(root/"study.json")
    setup = read(root/"setup/meta.json")
    require(alternate["table"] == 3 and alternate["parent"] == original["artifacts"]["start.nvm"] and
            alternate["verification"] and alternate["magic"] == "NV108B01", "unverified architecture")
    for folder, study in ((classic, original), (root, alternate)):
        for path, digest in study["artifacts"].items():
            require(journal.fingerprint(folder/path) == digest, "changed artifact")
    check = read(train/"audit.json")
    require(check["replayed"] and check["manifest_sha256"] == journal.fingerprint(train/"meta.json"),
            "unverified H105 run")
    old = read(classic/"setup/meta.json")
    require(old["iso"] == setup["iso"] == (state/"iso.sha256").read_text().split()[0] and
            [e["task"] for e in old["entries"]+setup["entries"]] == list(TASKS), "guest or task set")
    return dict(protocol="H108", role=section, runs=[], created=time.time(), iso=setup["iso"],
                setup=journal.fingerprint(root/"setup/meta.json"), study=journal.fingerprint(root/"study.json"),
                prior=check["manifest_sha256"], sources={k: journal.fingerprint(Path(__file__).parent/k)
                for k in ("long_study.py", "long_desk.py", "terminal_study.py", "H108.md", "exposure.py", "hundred.py")})


def run(state, root, section):
    os.umask(0o077)
    testing = section == "tests"
    folder = root/section
    meta = prepare(state, root, section)
    peak = i = 0
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp), \
            (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, state, training=False))
        journal.store(folder/"meta.json", meta)
        raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
        for arm, part, schedule in sessions(section):
            binary = engine(arm, testing)
            old, before, previous, tick = origin(root, section, arm, part, meta["runs"])
            require(journal.fingerprint(root.parent/old) == before, "invalid parent")
            save = f"H108/{section}/states/{arm}-{part}.nvm"
            guard = budget(folder, N, sizes(root.parent/binary), peak)
            entry = dict(arm=arm, part=part, first=i, previous=previous, tick=tick, old=old,
                         save=save, before=before, binary=binary, budget=guard)
            with process(root.parent/binary, N, root.parent/old, root.parent/save, expected_tick=tick) as (info, query):
                sample = Resources(info["pid"])
                for trial, episode, task, length in schedule:
                    for slot in range(length):
                        observe = not testing and slot < 6
                        role = "observe" if observe else "own"
                        if slot == 0 or (not testing and slot == 6):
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
            entry.update(after=journal.fingerprint(root.parent/save), info=info, count=i-entry["first"], pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json", meta)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("root", type=Path)
    cli.add_argument("section", choices=("classic", "balance", "tests"))
    args = cli.parse_args()
    run(args.guest.resolve(), args.root.resolve(), args.section)
