"""Restore an indexed four-port process and validate its physical replay suffix."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from . import study

SEED = 95231
BACKGROUND = "shift"
ARM = "local_direct"
POINT = 32


@contextmanager
def process(binary, folder):
    with Popen([binary], stdin=PIPE, stdout=PIPE, cwd=folder) as child:
        def request(kind, **kwargs):
            reply = exchange(child, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply")
            return reply

        yield request
        child.stdin.close()
        require(child.wait(timeout=10) == 0, "native checkpoint host failed")


def trigger(motor, number, tonic, transitions, expected, controlled):
    proposal, selected = motor.propose(tonic[expected["before"]], number)
    if controlled:
        selected = study.room.ACTIONS.index(expected["action"])
    action = study.key_for(selected)
    require(action == expected["action"], "different native decision")
    following, pulses = study.outcome(transitions, expected["before"], action)
    require(following == expected["after"], "different physical effect")
    receipt = motor.feedback(selected, pulses, number)
    require(runner.digest(proposal) == expected["proposal"] and runner.digest(receipt) == expected["receipt"],
            "native state continuation differs from the original uninterrupted history")


def examine(binary, source, fixtures):
    arm, seed, background = source["arm"], source["seed"], source["appearance"]
    mode = "frozen" if arm == "frozen_direct" else "local"
    route = "all" if arm == "local_all" else "direct"
    _, original, initial = fixtures["original"]
    _, shown, transitions = fixtures[background]
    with TemporaryDirectory(prefix="nerva-indexed-resume-") as temp:
        artifact = Path(temp) / "state.bin"
        completed = study.WARMUP + POINT
        with process(binary, temp) as request:
            def initialize(kind, **args):
                if kind == "init":
                    args.update(effect_protection="local_reserve", motor_feature_input=route)
                return request(kind, **args)

            init, motor = study.room.native_policy(initialize, seed, mode)
            require(init == source["init"], "different static graph")
            for number, row in enumerate(source["warmup"], 1):
                trigger(motor, number, original, initial, row, controlled=True)
            for row in source["rows"][:POINT]:
                trigger(motor, study.WARMUP + row["step"], shown, transitions, row, controlled=False)
            saved = request("save", path=str(artifact), expected_completed=completed)
            groups = motor.groups
            require(saved["completed"] == completed and saved["time_us"] == completed * init["frame_us"],
                    "incorrect snapshot boundary")
            require(artifact.stat().st_mode & 0o777 == 0o600, "checkpoint file was not private")
        with process(binary, temp) as request:
            resumed = request("resume", path=str(artifact), seed=seed, mode=mode, motor_groups=groups,
                              effect_protection="local_reserve", motor_feature_input=route,
                              expected_completed=completed, checkpoint_hash=saved["checkpoint_hash"])
            require({**resumed, "op": "save"} == saved, "restored checkpoint changed its receipt")
            motor = study.room.MotorChannels(request, mode, groups)
            for row in source["rows"][POINT:]:
                trigger(motor, study.WARMUP + row["step"], shown, transitions, row, controlled=False)
            final = request("save", path=str(Path(temp) / "final.bin"), expected_completed=study.WARMUP + study.DECISIONS)
    return {"seed": seed, "appearance": background, "arm": arm, "saved": saved,
            "continuation": study.DECISIONS - POINT, "final": final}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = runner.load(study.ARCHIVE)
    fixtures = study.fixtures()
    subset = [r for r in data["runs"] if r["seed"] == SEED and r["appearance"] == BACKGROUND
              and r["arm"] in (ARM, "local_all", "frozen_direct")]
    require(len(subset) == 3, "missing matched real-transition histories")
    binary = args.binary.resolve(strict=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        trials = list(pool.map(lambda row: examine(binary, row, fixtures), subset))
    require(not args.output.exists(), "record would replace an earlier result")
    runner.save(args.output, {"source": checksum(study.ARCHIVE), "binary": checksum(binary), "trials": trials})
    print(sum(row["continuation"] for row in trials), "native closed-loop opportunities matched after cold restart")


if __name__ == "__main__":
    main()
