"""Restart a four-port neural host without restarting its isolated Debian guest."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_live import capture as live
from . import restart, study

SEED = 95251
CUT = 16
STEPS = 32


def startup(request):
    def configured(kind, **kwargs):
        if kind == "init":
            kwargs.update(effect_protection="local_reserve", motor_feature_input="direct")
        return request(kind, **kwargs)

    return study.room.native_policy(configured, SEED, "local")


def run(binary, folder):
    frames = folder / "frames"
    frames.mkdir(mode=0o700, parents=True)
    rows = []
    with live.lab.guest(folder) as vm, restart.process(binary, folder) as reference:
        before = live.room.capture.Image.save(frames, live.room.capture.stable(vm))

        def segment(first, last, subject):
            nonlocal before
            for step in range(first, last + 1):
                opening, tonic = live.room.prestate(vm, frames, before)
                proposal, selected = reference_motor.propose(tonic, step)
                require(subject.propose(tonic, step) == (proposal, selected), "different native proposal")
                after, receipt = live.physical(vm, frames, opening, study.key_for(selected))
                actual = live.deliver(receipt)
                require(actual == selected, "different physically acknowledged motor port")
                pulses = live.room.feedback(opening.content, after.content)["pulse"]
                feedback = reference_motor.feedback(actual, pulses, step)
                require(subject.feedback(actual, pulses, step) == feedback, "different native receipt")
                rows.append({**receipt, "step": step, "tonic": tonic, "pulses": pulses,
                             "proposal": runner.digest(proposal), "receipt": runner.digest(feedback)})
                before = after

        def save_pair(subject, step):
            left, right = (folder / f"{name}-{step}.bin" for name in ("reference", "subject"))
            expected = reference("save", path=str(left), expected_completed=step)
            observed = subject("save", path=str(right), expected_completed=step)
            require(expected == observed and checksum(left) == checksum(right), "different raw checkpoint")
            return right, observed

        init, reference_motor = startup(reference)
        with restart.process(binary, folder) as subject:
            compared, motor = startup(subject)
            require(compared == init and motor.groups == reference_motor.groups, "different initial graph")
            segment(1, CUT, motor)
            path, saved = save_pair(subject, CUT)
        with restart.process(binary, folder) as subject:
            receipt = subject("resume", path=str(path), seed=SEED, mode="local", motor_groups=motor.groups,
                              effect_protection="local_reserve", motor_feature_input="direct",
                              expected_completed=CUT, checkpoint_hash=saved["checkpoint_hash"])
            require({**receipt, "op": "save"} == saved, "different restored state")
            segment(CUT + 1, STEPS, study.room.MotorChannels(subject, "local", motor.groups))
            _, final = save_pair(subject, STEPS)
    return {"seed": SEED, "binary": checksum(binary), "init": init, "saved": saved, "final": final, "rows": rows}


def replay(binary, saved, private):
    rows = saved["rows"]
    require(len(rows) == STEPS, "unexpected measured session length")
    sensor = live.fixture.sensors(private / "frames", rows) if private is not None else None
    effects = {tuple(p["pair"]): p["pulse"] for p in sensor["effects"]} if sensor else {}
    for step, row in enumerate(rows, 1):
        require(row["step"] == step and (step == 1 or rows[step - 2]["after"] == row["before"]),
                "guest frames are not continuous")
        live.deliver(row)
        if sensor is not None:
            require(row["tonic"] == sensor["tonic"][row["before"]] and
                    row["pulses"] == effects[row["before"], row["after"]], "different RGB-derived afferents")

    def segment(motor, records):
        for row in records:
            proposal, selected = motor.propose(row["tonic"], row["step"])
            require(selected == live.deliver(row) and runner.digest(proposal) == row["proposal"], "different native proposal")
            feedback = motor.feedback(selected, row["pulses"], row["step"])
            require(runner.digest(feedback) == row["receipt"], "different native receipt")

    with TemporaryDirectory(prefix="nerva-indexed-live-replay-") as temp:
        path = str(Path(temp) / "state.bin")
        with restart.process(binary, temp) as host:
            init, motor = startup(host)
            require(init == saved["init"], "different motor graph")
            segment(motor, rows[:CUT])
            boundary = host("save", path=path, expected_completed=CUT)
            require(boundary == saved["saved"], "different checkpoint before exit")
        with restart.process(binary, temp) as host:
            receipt = host("resume", path=path, seed=SEED, mode="local", motor_groups=motor.groups,
                           effect_protection="local_reserve", motor_feature_input="direct",
                           expected_completed=CUT, checkpoint_hash=boundary["checkpoint_hash"])
            require({**receipt, "op": "save"} == boundary, "different restored state")
            segment(study.room.MotorChannels(host, "local", motor.groups), rows[CUT:])
            final = host("save", path=str(Path(temp) / "final.bin"), expected_completed=STEPS)
            require(final == saved["final"], "different final checkpoint")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    if args.replay:
        replay(binary, runner.load(args.output), args.private)
    else:
        require(args.private is not None, "supply a private directory for physical capture")
        private = args.private.resolve()
        require(not private.exists() and not args.output.exists(), "record would replace existing results")
        require(not private.is_relative_to(study.HERE.parents[2]), "use private storage outside the repository")
        runner.save(args.output, run(binary, private))
    print(STEPS - CUT, "physically acknowledged choices and native responses matched after restart")


if __name__ == "__main__":
    main()
