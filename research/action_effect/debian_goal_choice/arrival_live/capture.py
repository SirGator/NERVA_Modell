"""One physically confirmed persistent learning session per isolated Debian instance."""

import argparse
import json
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random
from time import monotonic

from baby0.state import fingerprint
from baby0.vm import QEMU, require
from context_desktop_loop import study as desktop
from ndm_desktop import model
from ndm_desktop.vm import ISO
from neural_scaling import runner

from .. import physical
from ..arrival_live_native.verify import BINARY
from ..layout_native import lab
from ..layout_native.study import sources as guest_sources
from ..online.live import FEEDBACK_AT, SENSOR_BINARY, ports, stream, transduce
from ..physical import GOALS, capture

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
CASES = ((93911, "pattern", True), (93912, "light", True), (93913, "pattern", False))
MODES = ("pair", "confirmed", "disconnected", "frozen")
ALL = (*MODES, "random")
ENDS = (72, 96, 120)


def sources():
    native = HERE.parent / "arrival_live_native"
    files = (HERE / "PLAN.md", Path(__file__), native / "src/main.rs", native / "src/stream.rs",
             native / "Cargo.toml", native / "Cargo.lock", HERE.parent / "arrival/src/main.rs",
             HERE.parent / "native/src/main.rs", LAB / "examples/baby1_sensor.rs",
             LAB / "sensor_adaptation/receptors.rs")
    return guest_sources() | {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def schedule(seed):
    rng = Random(seed ^ 0xDEB1A601)
    return {i: rng.sample(GOALS, len(GOALS)) for i in range(1, 121)}


def test_order(seed, end):
    return Random(seed ^ 0xA732 ^ end).sample(list(product(ALL, GOALS)), 15)


def random_choices(seed, end):
    rng = Random(seed ^ 0x2BB7100 ^ end)
    return {goal: rng.choice(GOALS) for goal in GOALS}


def panel(folder, stack, seed):
    clients, inventories = {}, {}
    model.BIN = BINARY.resolve(strict=True)
    for mode in MODES:
        path = folder / mode
        path.mkdir()
        host = stack.enter_context(model.connected(path, []))
        inventories[mode] = stream(host, "init", seed=seed, mode=mode, motor_groups=ports(seed))
        clients[mode] = host
    model.BIN = SENSOR_BINARY.resolve(strict=True)
    require(all(i == inventories["pair"] for i in inventories.values()), "different graphs")
    return clients, inventories


def probes(clients, cues):
    return {mode: {goal: stream(host, "probe", goal={
        "feedback_us": FEEDBACK_AT, "pulses": cues[goal],
    })["decision"] for goal in GOALS} for mode, host in clients.items()}


def experience(clients, seed, row):
    # Only the actual HID port and sensory responses enter a learning call.
    delivered = row["event"].get("hid", "wait")
    episode = {"motor_ports": ports(seed).get(delivered, []), "pulses": row["pulses"],
               "feedback_us": FEEDBACK_AT}
    return {mode: stream(host, "experience", episode=episode)["trace"]
            for mode, host in clients.items()}


def physical_step(vm, frames, before, action):
    start = capture.Image.save(frames, vm.read())
    require(start.content == before.content, "different pre-action frame")
    events = []
    vm.device.log = events.append
    started = monotonic()
    event = lab.key(vm, action)
    after = capture.Image.save(frames, desktop.next_picture(vm, started))
    return {"action": action, "reports": [r["values"] for r in events if r["type"] == "keys"],
            "event": event, "before": start.key, "after": after.key}


def reset(vm, frames, before, action):
    if action != "wait":
        capture.erase(vm)
    restored = capture.Image.save(frames, desktop.next_picture(vm, monotonic()))
    require(restored.content == before.content, "failed to restore common screen")
    return restored.key


def session(folder, seed, scene, switch, cues, images, emit):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    orders = schedule(seed)
    with lab.guest(folder, None, desktop.ORIGIN) as vm, ExitStack() as stack:
        capture.place(vm, capture.SCENES[scene][0])
        require(vm.act("click", "arrival-setup")["event"] == {"click": scene, "used": True},
                "wrong GTK scene")
        capture.place(vm, capture.ERASE)
        capture.erase(vm, used=False)
        before = capture.Image.save(frames, capture.stable(vm))
        require(before.key == images["before"], "different scene reference")
        clients, initial = panel(folder, stack, seed)
        emit({"kind": "start", "initial": initial, "screen": before.key, "groups": ports(seed)})
        emit({"kind": "probe", "block": 0, "decisions": probes(clients, cues)})
        print(seed, "guest and native controls initialized", flush=True)
        for previous, end in zip((0, 72, 96), ENDS, strict=True):
            receipt = lab.set_layout(vm, switch and end == 96)
            emit({"kind": "layout", "first": previous + 1, "receipt": receipt})
            for block in range(previous + 1, end + 1):
                for action in orders[block]:
                    row = physical_step(vm, frames, before, action)
                    effect = transduce(frames, [row["before"], row["after"]], bands=False)[1]
                    require(not effect["repeat"]["difference_8"], "nonzero repeat")
                    row["pulses"] = effect["actual"]["difference_8"]
                    row["traces"] = experience(clients, seed, row)
                    row["restored"] = reset(vm, frames, before, action)
                    emit({"kind": "training", "block": block, **row})
                if block % 24 == 0:
                    print(seed, "acquired through", block, flush=True)
            selected = probes(clients, cues)
            emit({"kind": "probe", "block": end, "decisions": selected})
            random = random_choices(seed, end)
            for mode, goal in test_order(seed, end):
                choice = random[goal] if mode == "random" else selected[mode][goal]["choice"]
                require(choice in ("a", "b", "abstain", "wait"), "unknown motor response")
                action = "wait" if choice == "abstain" else choice
                row = physical_step(vm, frames, before, action)
                row["restored"] = reset(vm, frames, before, action)
                emit({"kind": "trial", "block": end, "mode": mode, "goal": goal, **row})
            print(seed, "physical endpoint", end,
                  [selected["confirmed"][g]["choice"] for g in GOALS], flush=True)


def collect(root, case):
    seed, scene, switch = case
    cues, images = physical.load_views()
    folder = root / str(seed)
    folder.mkdir(mode=0o700)
    path = folder / "journal.jsonl"
    with path.open("x", encoding="utf-8") as log:
        def emit(row):
            print(json.dumps(row, separators=(",", ":"), sort_keys=True), file=log, flush=True)
        try:
            session(folder, seed, scene, switch, cues[scene], images[scene], emit)
        except Exception as err:
            (folder / "failure.log").write_text(traceback.format_exc())
            emit({"kind": "failure", "reason": type(err).__name__})
            print(seed, "failure", type(err).__name__, flush=True)
        else:
            emit({"kind": "complete"})
    return journal(folder, case)


def journal(folder, case):
    seed, scene, switch = case
    return {"seed": seed, "scene": scene, "switch": switch,
            "records": [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]}


def metadata():
    return {"sources": sources(), "iso": ISO, "qemu": fingerprint(QEMU),
            "host": fingerprint(BINARY), "sensor": fingerprint(SENSOR_BINARY),
            "references": runner.digest(physical.load_views())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    root = args.private.resolve()
    require(not ARCHIVE.exists(), "preserve existing results")
    info = metadata()
    root.mkdir(mode=0o700)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(collect, root, case) for case in CASES]
        records = [job.result() for job in jobs]
    require(info == metadata(), "native dependencies changed")
    RESULTS.mkdir()
    runner.save(ARCHIVE, {**info, "sessions": records})


if __name__ == "__main__":
    main()
