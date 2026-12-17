"""Physical reader loop. No transition table is used to produce an input or a key."""

import argparse
import json
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from multiprocessing import get_context
from pathlib import Path
from random import Random
from time import monotonic_ns

from baby0.state import fingerprint
from baby0.vm import require
from ndm_desktop import model
from neural_scaling import runner

from ..affordance_lab import capture as fixture
from ..affordance_lab import lab
from ..affordance_lab.lab import room
from ..affordance_policy import study as policy

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
PILOT = OUT / "calibration.json.gz"
ARCHIVE = OUT / "observations.json.gz"
COMPATIBILITY = policy.RESULTS / "compatibility.json"
REVISION = "9ae4d68c2b594908d900d609d3a02caa1f72fb3a"
CHECK = 94601
SEEDS = (94811, 94812, 94813, 94814)
RESET = ("esc", "esc", "up", "up")


def design(seed):
    if seed == CHECK:
        return ("frozen", "copy_off"), 8
    return Random(seed ^ 0xD024).sample(policy.MODES, len(policy.MODES)), 64


@contextmanager
def motor(folder, seed, mode, binary, *, protection=None):
    """The optional extension is available to separate studies, inactive in this cohort."""
    if mode == "uniform":
        yield None, None
        return
    require(protection is None or protection in ("strong_depression", "local_reserve"),
            "unknown experimental configuration")
    folder.mkdir()
    model.BIN = binary.resolve(strict=True)
    with model.connected(folder, []) as host:
        def request(kind, **kwargs):
            if kind == "init" and protection is not None:
                kwargs["effect_protection"] = protection
            response = model.exchange(host.proc, {"op": kind, **kwargs})
            require(response.get("op") == kind, "native request failed")
            return response
        yield policy.native_policy(request, seed, mode)


def physical(vm, frames, before, key):
    if key == "wait":
        require(vm.read() == before.content, "unstable pre-image")
        start = monotonic_ns()
        event = vm.act("wait", "reader")["event"]
        require(event == {}, "unexpected actuator output during wait")
        after = room.capture.Image.save(frames, room.desktop.next_picture(vm, start / 1e9))
        row = {"action": key, "before": before.key, "after": after.key, "reports": [],
               "event": event, "elapsed_us": (monotonic_ns() - start) // 1_000}
    else:
        after, row = lab.measure(vm, frames, before, key)
    return after, row


def deliver(row):
    """Bind the physical receipt, including the keyboard break report, to one port."""
    event = row["event"]
    if row["action"] == "wait":
        require(not row["reports"] and event == {}, "wait crossed the keyboard")
        return None
    key = event["key"]
    require(key == row["action"] and event["hardware"] == lab.QCODE[key]
            and row["reports"] == [[key], []], "hardware did not acknowledge the proposed port")
    return policy.ACTIONS.index(key)


def lap(vm, frames, before, motor_host, seed, horizon, emit):
    rng = Random(seed ^ 0x6E34BA18)
    for step in range(1, horizon + 1):
        fresh, tonic = room.prestate(vm, frames, before)
        if motor_host:
            proposal, selected = motor_host.propose(tonic, step)
            key = policy.ACTIONS[selected] if selected is not None else "wait"
        else:
            proposal, key = None, rng.choice(policy.ACTIONS)
        emit({"kind": "decision", "step": step, "tonic": tonic, "proposal": proposal, "action": key})
        after, row = physical(vm, frames, fresh, key)
        emit({"kind": "physical", "step": step, **row})
        actual = deliver(row)
        signals = room.feedback(fresh.content, after.content)
        response = motor_host.feedback(actual, signals["pulse"], step) if motor_host else None
        emit({"kind": "response", "step": step, "receipt": response, **signals})
        before = after
    return before


def session(folder, seed, binary, emit):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    modes, horizon = design(seed)
    with lab.guest(folder) as vm:
        before = room.capture.Image.save(frames, room.capture.stable(vm))
        cold = before.key
        emit({"kind": "start", "cold": cold})
        for mode in modes:
            emit({"kind": "arm", "mode": mode})
            for action in RESET:
                before, record = physical(vm, frames, before, action)
                emit({"kind": "prepare", **record})
            require(before.key == cold, "independent lap did not restore the common start")
            before, wait = physical(vm, frames, before, "wait")
            emit({"kind": "idle", **wait})
            require(before.key == cold, "start screen changed during idle control")
            with motor(folder / mode, seed, mode, binary) as (init, host):
                emit({"kind": "init", "graph": init, "groups": host.groups if host else None})
                before = lap(vm, frames, before, host, seed, horizon, emit)
            print(seed, mode, horizon, "physical opportunities complete", flush=True)


def collect(root, seed, binary):
    folder = root / str(seed)
    folder.mkdir(mode=0o700)
    records = []
    with (folder / "journal.jsonl").open("x", encoding="utf-8") as file:
        def emit(row):
            print(json.dumps(row, sort_keys=True, separators=(",", ":")), file=file, flush=True)
            records.append(row)
        try:
            session(folder, seed, binary, emit)
        except Exception as exc:
            (folder / "failure.log").write_text(traceback.format_exc())
            emit({"kind": "failure", "reason": type(exc).__name__})
            print(seed, "failure", type(exc).__name__, flush=True)
        else:
            emit({"kind": "complete"})
    return {"seed": seed, "records": records}


def sources():
    files = (HERE / "PLAN.md", Path(__file__), Path(policy.__file__), COMPATIBILITY,
             policy.CORPUS, policy.STATE_TABLE, policy.ARCHIVE)
    return fixture.sources() | {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def metadata(binary):
    info = fixture.metadata()
    reference = runner.load(fixture.ARCHIVE)
    require(all(info[k] == reference[k] for k in ("iso", "sensor", "phasic", "threshold", "qemu")),
            "different guest or transducers")
    host = fingerprint(binary)
    require(host == runner.load(COMPATIBILITY)["compatible_host"], "wrong indexed host")
    return {**{k: v for k, v in info.items() if k != "seed"},
            "sources": sources(), "host": host, "revision": REVISION}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("calibrate", "baseline"))
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    root = args.private.resolve()
    binary = args.binary.resolve(strict=True)
    require(not root.is_relative_to(LAB.parent), "keep raw RGB outside repository")
    info = metadata(binary)
    if args.phase == "calibrate":
        require(not PILOT.exists(), "preserve calibration")
        OUT.mkdir(exist_ok=True)
        root.mkdir(mode=0o700)
        runner.save(root / "sources.json", info)
        data = {**info, "sessions": [collect(root, CHECK, binary)]}
        runner.save(PILOT, data)
        from .analysis import calibration
        calibration(data)
        print("Exact calibration against published histories")
    else:
        from .analysis import calibration
        require(not ARCHIVE.exists() and not any((root / str(s)).exists() for s in SEEDS),
                "preserve prior observations")
        require(runner.load(root / "sources.json") == info, "changed setup after calibration")
        calibration(runner.load(PILOT))
        with ProcessPoolExecutor(max_workers=4, mp_context=get_context("spawn")) as workers:
            jobs = [workers.submit(collect, root, seed, binary) for seed in SEEDS]
            sessions = [job.result() for job in jobs]
        runner.save(ARCHIVE, {**info, "sessions": sessions})
    require(info == metadata(binary), "dependencies changed during measurement")


if __name__ == "__main__":
    main()
