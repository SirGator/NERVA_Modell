"""Fresh offline Debian sessions. The experimenter never supplies a desired action."""

import argparse
import json
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from multiprocessing import get_context
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import QEMU, require
from ndm_desktop import model
from ndm_desktop.vm import ISO
from neural_scaling import runner

from ..intrinsic_native.study import binding
from ..layout_native.study import sources as guest_sources
from ..online.live import stream
from . import room
from .room import HERE, LAB

RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
BINARY = LAB / "target/release/nerva-contextual-motor"
SEEDS = (94041, 94042, 94043)
MODES = ("local", "frozen", "copy_off", "legacy", "late")
YOKED = tuple("yoked_" + name for name in MODES[1:])
ALL = (*MODES, "random")


def sections(seed):
    for phase, letter in enumerate("bab" if seed == 94042 else "aba", 1):
        yield phase, "pattern", letter, range(16 * (phase - 1) + 1, 16 * phase + 1)
    for index, (scene, letter) in enumerate(
            (("pattern", "a"), ("pattern", "b"), ("light", "a"), ("light", "b")), 4):
        yield index, scene, letter, [45 + index]


def order(seed, slot):
    names = ALL if slot <= 48 else MODES
    return Random((seed << 8) ^ 0xD1614 ^ slot).sample(names, len(names))


def random_action(seed, slot):
    return Random((seed << 8) ^ 0x7DE12 ^ slot).choice(("a", "b", "wait"))


def groups(seed):
    return binding(seed, "intrinsic")


def panel(folder, stack, seed):
    clients, inventories = {}, {}
    model.BIN = BINARY.resolve(strict=True)
    for arm in (*MODES, *YOKED):
        mode = arm.removeprefix("yoked_")
        path = folder / arm
        path.mkdir()
        host = stack.enter_context(model.connected(path, []))
        inventories[arm] = stream(host, "init", seed=seed, mode=mode, motor_groups=groups(seed))
        clients[arm] = host
    return clients, inventories


def propose(clients, slot, tonic):
    operation = "propose" if slot <= 48 else "probe"
    return {arm: stream(host, operation, tonic=tonic) for arm, host in clients.items()}


def commit(clients, arm, outcome):
    if arm == "random":
        return {}
    # Only the acknowledged output and physically measured receptor packets.
    motor = outcome["event"].get("hid", "wait")
    listen = (arm, *YOKED) if arm == "local" else (arm,)
    return {name: stream(clients[name], "feedback", motor=motor, pulses=outcome["pulse"])
            for name in listen}


def session(folder, seed, emit):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    references = room.reference()
    with room.lab.guest(folder, None, room.desktop.ORIGIN) as vm, ExitStack() as stack:
        clients, initial = panel(folder, stack, seed)
        emit({"kind": "start", "initial": initial, "groups": groups(seed)})
        for phase, scene, letter, slots in sections(seed):
            pre, receipts = room.fill(vm, frames, scene, letter, phase in (1, 6), phase > 1)
            emit({"kind": "setup", "phase": phase, "scene": scene, "context": letter,
                  "receipts": receipts, "before": pre.key})
            require(pre.key == references[scene, letter, "idle"]["before"], "different scene")
            for action in ("wait", "idle"):
                row = room.act(vm, frames, pre, action)
                row.update(room.restore(vm, frames, pre, letter, action))
                emit({"kind": "control", "phase": phase, **row})
            print(seed, "phase", phase, scene, letter, "ready", flush=True)
            for slot in slots:
                before, tonic = room.prestate(vm, frames, pre)
                choices = propose(clients, slot, tonic)
                emit({"kind": "choice", "slot": slot, "phase": phase, "before": before.key,
                      "tonic": tonic, "proposals": choices})
                for arm in order(seed, slot):
                    action = (random_action(seed, slot) if arm == "random"
                              else choices[arm]["action"])
                    require(action in ("a", "b", "wait"), "unknown motor decision")
                    row = room.act(vm, frames, before, action)
                    emit({"kind": "attempt", "slot": slot, "arm": arm, **row})
                    feedback = commit(clients, arm, row) if slot <= 48 else {}
                    restore = room.restore(vm, frames, before, letter, action)
                    emit({"kind": "return", "slot": slot, "arm": arm,
                          "feedback": feedback, **restore})
                if slot % 8 == 0:
                    print(seed, slot, "complete", flush=True)


def collect(root, seed):
    folder = root / str(seed)
    folder.mkdir(mode=0o700)
    with (folder / "journal.jsonl").open("x", encoding="utf-8") as log:
        def emit(row):
            print(json.dumps(row, separators=(",", ":"), sort_keys=True), file=log, flush=True)
        try:
            session(folder, seed, emit)
        except Exception as err:
            (folder / "failure.log").write_text(traceback.format_exc())
            emit({"kind": "failure", "reason": type(err).__name__})
            print(seed, "failure", type(err).__name__, flush=True)
        else:
            emit({"kind": "complete"})
    return journal(root, seed)


def journal(root, seed):
    path = root / str(seed) / "journal.jsonl"
    return {"seed": seed, "records": [json.loads(line) for line in path.read_text().splitlines()]}


def sources():
    native = HERE.parent / "adaptive_motor"
    files = [HERE / "PLAN.md", Path(__file__), Path(room.__file__),
             native / "Cargo.toml", native / "Cargo.lock", *native.glob("src/*.rs"),
             HERE.parent / "intrinsic_native/study.py", HERE.parent / "online/live.py",
             HERE.parent / "saturation/study.py", HERE.parent / "saturation_detail/study.py",
             LAB / "action_effect/debian_trajectories/capture.py",
             LAB / "examples/baby1_sensor.rs", LAB / "sensor_adaptation/receptors.rs",
             room.DETAIL, room.THRESHOLD_LOG, room.detail.CORPUS,
             HERE.parent / "saturation_detail/src/main.rs",
             LAB / "context_desktop_loop/study.py", LAB / "ndm_desktop/model.py"]
    return guest_sources() | {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def metadata():
    refs = [[*key, r] for key, r in sorted(room.reference().items())]
    return {"sources": sources(), "iso": ISO, "qemu": fingerprint(QEMU),
            "host": fingerprint(BINARY), "sensor": fingerprint(room.corpus.BINARY),
            "phasic": fingerprint(room.detail.BINARY), "references": runner.digest(refs),
            "threshold": room.THRESHOLD}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    root = args.private.resolve()
    require(not ARCHIVE.exists() and not root.is_relative_to(LAB.parent),
            "preserve existing results and keep private RGB outside repository")
    info = metadata()
    root.mkdir(mode=0o700)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(collect, root, seed) for seed in SEEDS]
        records = [job.result() for job in jobs]
    RESULTS.mkdir()
    runner.save(ARCHIVE, {**info, "sessions": records})
    require(info == metadata(), "native dependencies changed")


if __name__ == "__main__":
    main()
