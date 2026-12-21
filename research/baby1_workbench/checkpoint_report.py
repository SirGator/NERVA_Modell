"""Compare verified Baby-1 long-run checkpoints at the same model step."""

import argparse
import json
from pathlib import Path

from baby0.state import load
from baby0.vm import require

from .study import audit


ARMS = ("joint-tie-break", "frozen", "random")


def compare_checkpoints(root, seed, step, *, motor_feedback=False, motor_adaptation=False):
    require(not (motor_feedback and motor_adaptation), "choose one motor intervention")
    summaries = []
    design = initial_image = inventory = None
    if motor_feedback:
        arms = [(root / "native", "joint-tie-break", False),
                (root / "feedback", "joint-tie-break", True)]
    elif motor_adaptation:
        arms = [(root / "native", "joint-tie-break", False),
                (root / "adaptation", "joint-motor-adaptation", False)]
    else:
        arms = [(root / f"{seed}-{arm}", arm, False) for arm in ARMS]
    for folder, arm, feedback in arms:
        summary = audit(folder, at_step=step)
        cfg = load(folder / "manifest.json")
        require(summary["seed"] == seed and summary["arm"] == arm, "unexpected seed or arm")
        require(cfg.get("motor_feedback", False) is feedback,
                "unexpected motor feedback configuration")
        shared = {key: value for key, value in cfg.items() if key not in ("arm", "motor_feedback")}
        if design is None:
            design = shared
        require(shared == design, "paired run configuration differs")

        with (folder / "journal.jsonl").open(encoding="utf-8") as journal:
            start = json.loads(next(journal))
            position = json.loads(next(journal))
            if cfg.get("note_target") is not None:
                require(position["kind"] == "note_instruction", "paired note instruction missing")
                position = json.loads(next(journal))
            first = json.loads(next(journal))
        require((start["kind"], position["kind"], first["kind"]) == ("start", "position", "live"),
                "paired run is missing its initial observations")
        topology = tuple(first["result"][key] for key in ("cells", "edges", "topology"))
        if initial_image is None:
            initial_image = position["after"]
            inventory = topology
        require(position["after"] == initial_image and topology == inventory,
                "paired initial image or network differs")
        summaries.append(summary)
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guests", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--at-step", type=int, required=True)
    motors = parser.add_mutually_exclusive_group()
    motors.add_argument("--motor-feedback", action="store_true",
                        help="compare plastic runs in the native and feedback subdirectories")
    motors.add_argument("--motor-adaptation", action="store_true",
                        help="compare plastic runs in the native and adaptation subdirectories")
    args = parser.parse_args()
    print(json.dumps(compare_checkpoints(
        args.guests, args.seed, args.at_step, motor_feedback=args.motor_feedback,
        motor_adaptation=args.motor_adaptation
    ), indent=2))


if __name__ == "__main__":
    main()
