"""One event stream per fresh native network, no environmental restoration during a run."""

import argparse
import json
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import require
from ndm_desktop import model
from neural_scaling import runner

from ..adaptive_motor import study as replay
from ..saturation_live import capture as live
from ..saturation_live import room

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = (94071, 94072, 94073)
SCENE = "shape"
HORIZON = 64
MODES = {"trained": "local", "trained_frozen": "frozen", "direct": "local", "direct_frozen": "frozen"}
ARMS = (*MODES, "random_ab", "alternating")


def schedule(seed):
    for letter in ("ba" if seed == 94072 else "ab"):
        rng = Random((seed << 8) ^ ord(letter) ^ 0xD17E)
        for arm in rng.sample(ARMS, len(ARMS)):
            yield letter, arm


def control(seed, letter, arm):
    if arm == "random_ab":
        rng = Random(seed ^ 0xBA54)
        return [rng.choice("ab") for _ in range(HORIZON)]
    require(arm == "alternating", "unexpected non-neural action source")
    return [replay.OPPOSITE[letter] if slot % 2 == 0 else letter for slot in range(HORIZON)]


def training(seed):
    stimuli, _ = replay.stimuli()
    rng = Random(seed ^ 0xA488C0)
    for _ in range(9):
        for letter, motor in rng.sample(list(product("ab", repeat=2)), 4):
            tonic, pulses = stimuli["pattern", letter, motor]
            yield {"tonic": tonic, "motor": motor, "pulses": pulses}


def connect(stack, path, seed, arm):
    path.mkdir()
    model.BIN = live.BINARY.resolve(strict=True)
    client = stack.enter_context(model.connected(path, []))
    graph = live.stream(client, "init", seed=seed, mode=MODES[arm], motor_groups=live.groups(seed))
    return client, graph


def pretrain(host, packet):
    return {"proposal": live.stream(host, "propose", tonic=packet["tonic"]),
            "feedback": live.stream(host, "feedback", motor=packet["motor"], pulses=packet["pulses"])}


def feedback(host, row):
    return live.stream(host, "feedback", motor=row["event"].get("hid", "wait"), pulses=row["pulse"])


def rollout(vm, frames, seed, arm, letter, pre, host, emit):
    external = control(seed, letter, arm) if not host else None
    for slot in range(1, HORIZON + 1):
        # The preceding measured post-image is a mandatory interlock and the next input.
        before, tonic = room.prestate(vm, frames, pre)
        decision = live.stream(host, "propose", tonic=tonic) if host else None
        action = decision["action"] if host else external[slot - 1]
        require(action in ("a", "b", "wait"), "unrecognized physical action")
        emit({"kind": "proposal", "slot": slot, "before": before.key, "tonic": tonic,
              "native": decision, "action": action})
        outcome = room.act(vm, frames, before, action)
        emit({"kind": "physical", "slot": slot, **outcome})
        receipt = feedback(host, outcome) if host else None
        emit({"kind": "receipt", "slot": slot, "native": receipt})
        key = outcome["after"]
        pre = room.capture.Image(room.desktop.read_rgb(frames, key), key)


def session(folder, seed, emit):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    bases = {}
    with room.lab.guest(folder, None, room.desktop.ORIGIN) as vm:
        for index, (letter, arm) in enumerate(schedule(seed)):
            pre, receipts = room.fill(vm, frames, SCENE, letter, refresh=index == 0, filled=False)
            emit({"kind": "start", "arm": arm, "letter": letter, "before": pre.key,
                  "keys": receipts, "scene": SCENE})
            require(pre.key == bases.setdefault(letter, pre.key), "different initial image")
            emit({"kind": "idle", **room.act(vm, frames, pre, "idle")})
            with ExitStack() as stack:
                host = None
                if arm in MODES:
                    path = folder / f"{letter}-{arm}"
                    host, graph = connect(stack, path, seed, arm)
                    emit({"kind": "graph", "initial": graph, "groups": live.groups(seed)})
                    if arm.startswith("trained"):
                        for packet in training(seed):
                            emit({"kind": "experience", **packet, **pretrain(host, packet)})
                rollout(vm, frames, seed, arm, letter, pre, host, emit)
            emit({"kind": "end"})
            print(seed, letter, arm, HORIZON, "complete", flush=True)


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
    return live.journal(root, seed)


def sources():
    files = (HERE / "PLAN.md", Path(__file__), Path(replay.__file__))
    return live.sources() | {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def metadata():
    meta = live.metadata()
    reference = runner.load(live.ARCHIVE)
    require(all(meta[k] == reference[k] for k in ("host", "sensor", "phasic", "threshold", "iso")),
            "use the published live host and sensors")
    return {**meta, "sources": sources(), "scene": SCENE, "horizon": HORIZON}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    root = args.private.resolve()
    require(not ARCHIVE.exists() and not root.is_relative_to(LAB.parent),
            "keep private RGB outside repository and retain existing observations")
    meta = metadata()
    root.mkdir(mode=0o700)
    runner.save(root / "sources.json", meta)
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, seed) for seed in SEEDS]
        records = [job.result() for job in jobs]
    RESULTS.mkdir()
    runner.save(ARCHIVE, {**meta, "sessions": records})
    require(meta == metadata(), "acquisition dependencies changed")


if __name__ == "__main__":
    main()
