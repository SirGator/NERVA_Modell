"""Compare verified Baby-1 long-run checkpoints at the same model step."""

import argparse
import json
import math
import time
from pathlib import Path

from baby0.state import load
from baby0.vm import require

from .study import (
    BLOCKED_QUORUM_RECOVERY_ARM, BLOCKED_QUORUM_RECOVERY_STEPS, FROZEN_MOTOR_REGULATION_ARM,
    MOTOR_ADAPTATION_ARMS,
    MOTOR_HOMEOSTASIS_ARM, MOTOR_REGULATION_ARM, MOTOR_REGULATION_ARMS,
    QUORUM_WINDOW_ARM, QUORUM_WINDOWS_US, SENSORY_ADAPTATION_ARM, audit,
)


ARMS = ("joint-tie-break", "frozen", "random")


def wait_for_checkpoints(folders, step, seconds):
    require(math.isfinite(seconds) and seconds >= 0, "invalid checkpoint wait duration")
    deadline = time.monotonic() + seconds
    pending = {folder: folder / "current.json" for folder in folders}
    while pending:
        for folder, marker in list(pending.items()):
            if not marker.exists() and not marker.is_symlink():
                continue
            try:
                complete = load(marker)["step"] >= step
            except FileNotFoundError:
                continue
            if complete:
                del pending[folder]
        if pending:
            remaining = deadline - time.monotonic()
            require(remaining > 0, f"checkpoint {step} still pending in: "
                    + ", ".join(sorted(folder.name for folder in pending)))
            time.sleep(min(10, remaining))


def compare_checkpoints(root, seed, step, *, motor_feedback=False, motor_adaptation=False,
                        include_controls=False, cycle_control=False, motor_duration=False,
                        motor_threshold=False, quorum_window=False, quorum_feedback=False, quorum_controls=False,
                        quorum_widths=False, quorum_recovery=False, recovery_depths=False, motor_regulation=False,
                        motor_homeostasis=False, sensory_adaptation=False, motor_plasticity=False,
                        from_step=None, wait_seconds=None):
    require(sum((motor_feedback, motor_adaptation, cycle_control, motor_duration,
                 motor_threshold, quorum_window, quorum_feedback, quorum_controls, quorum_widths,
                 quorum_recovery, recovery_depths, motor_regulation, motor_homeostasis, sensory_adaptation,
                 motor_plasticity)) <= 1,
            "choose one motor intervention")
    require(not include_controls or motor_adaptation, "controls require motor adaptation")
    summaries = []
    design = initial_image = inventory = None
    if motor_duration:
        arms = [(root / folder, arm, False)
                for folder, arm in zip(("adaptation", "two-step"), MOTOR_ADAPTATION_ARMS[:2], strict=True)]
    elif motor_threshold:
        arms = [(root / "adaptation", MOTOR_ADAPTATION_ARMS[0], False),
                (root / "slow-threshold", MOTOR_ADAPTATION_ARMS[2], False)]
    elif quorum_window:
        arms = [(root / "native", "joint-tie-break", False),
                (root / "quorum-window", QUORUM_WINDOW_ARM, False)]
    elif quorum_widths:
        arms = [(root / f"window-{width}", arm, False)
                for arm, width in QUORUM_WINDOWS_US.items()
                if arm not in (*BLOCKED_QUORUM_RECOVERY_STEPS, *MOTOR_REGULATION_ARMS)]
    elif quorum_recovery:
        arms = [(root / "inhibition", QUORUM_WINDOW_ARM, True),
                (root / "recovery", BLOCKED_QUORUM_RECOVERY_ARM, True)]
    elif motor_regulation:
        arms = [(root / "inhibition", QUORUM_WINDOW_ARM, True),
                (root / "regulation", MOTOR_REGULATION_ARM, True)]
    elif motor_plasticity:
        arms = [(root / "regulation", MOTOR_REGULATION_ARM, True),
                (root / "frozen", FROZEN_MOTOR_REGULATION_ARM, True)]
    elif motor_homeostasis:
        arms = [(root / "regulation", MOTOR_REGULATION_ARM, True),
                (root / "homeostasis", MOTOR_HOMEOSTASIS_ARM, True)]
    elif sensory_adaptation:
        arms = [(root / "regulation", MOTOR_REGULATION_ARM, True),
                (root / "sensory", SENSORY_ADAPTATION_ARM, True)]
    elif recovery_depths:
        arms = [(root / f"recovery-{steps}", arm, True)
                for arm, steps in BLOCKED_QUORUM_RECOVERY_STEPS.items()]
    elif cycle_control:
        arms = [(root / folder, "joint-motor-adaptation", False)
                for folder in ("adaptation", "cycle-control")]
    elif motor_feedback or quorum_feedback:
        arm = QUORUM_WINDOW_ARM if quorum_feedback else "joint-tie-break"
        arms = [(root / "native", arm, False), (root / "feedback", arm, True)]
    elif motor_adaptation:
        arms = [(root / "native", "joint-tie-break", False),
                (root / "adaptation", "joint-motor-adaptation", False)]
        if include_controls:
            arms.extend((root / arm, arm, False) for arm in ARMS[1:])
    else:
        controls = (QUORUM_WINDOW_ARM, *ARMS[1:]) if quorum_controls else ARMS
        arms = [(root / f"{seed}-{arm}", arm, False) for arm in controls]
    if wait_seconds is not None:
        wait_for_checkpoints((folder for folder, _, _ in arms), step, wait_seconds)
    for folder, arm, feedback in arms:
        checkpoint = {"at_step": step}
        if from_step is not None:
            checkpoint["from_step"] = from_step
        summary = audit(folder, **checkpoint)
        cfg = load(folder / "manifest.json")
        require(summary["seed"] == seed and summary["arm"] == arm, "unexpected seed or arm")
        require(cfg.get("motor_feedback", False) is feedback,
                "unexpected motor feedback configuration")
        if any((motor_duration, motor_threshold, quorum_window, motor_feedback,
                quorum_feedback, quorum_controls, quorum_widths, quorum_recovery, recovery_depths,
                motor_regulation, motor_homeostasis, sensory_adaptation, motor_plasticity)):
            require(not cfg.get("reachable_quorum") and not cfg.get("avoid_position_cycle"),
                    "motor comparison requires native actions")
        excluded = {"arm", "motor_feedback"}
        if cycle_control:
            guarded = folder.name == "cycle-control"
            for flag in ("reachable_quorum", "avoid_position_cycle"):
                require(cfg.get(flag, False) is guarded, f"unexpected {flag} setting")
                excluded.add(flag)
        shared = {key: value for key, value in cfg.items() if key not in excluded}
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
    parser.add_argument("--from-step", type=int,
                        help="also report actions after this earlier committed checkpoint")
    parser.add_argument("--wait-seconds", type=float,
                        help="wait for every arm's committed checkpoint before auditing")
    motors = parser.add_mutually_exclusive_group()
    motors.add_argument("--motor-feedback", action="store_true",
                        help="compare plastic runs in the native and feedback subdirectories")
    motors.add_argument("--motor-adaptation", action="store_true",
                        help="compare plastic runs in the native and adaptation subdirectories")
    motors.add_argument("--cycle-control", action="store_true",
                        help="compare motor adaptation with and without host cycle control")
    motors.add_argument("--motor-duration", action="store_true",
                        help="compare one-step and two-step native motor adaptation")
    motors.add_argument("--motor-threshold", action="store_true",
                        help="compare default and slow intrinsic motor-threshold adaptation")
    motors.add_argument("--quorum-window", action="store_true",
                        help="compare exact ties with the native 15-microsecond quorum window")
    motors.add_argument("--quorum-feedback", action="store_true",
                        help="compare the native quorum window with and without blocked-motion feedback")
    motors.add_argument("--quorum-recovery", action="store_true",
                        help="compare inhibitory feedback with one-step blocked-direction exclusion")
    motors.add_argument("--motor-regulation", action="store_true",
                        help="compare local motor regulation with matched native inhibitory feedback")
    motors.add_argument("--motor-plasticity", action="store_true",
                        help="compare identical motor regulation with and without synaptic learning")
    motors.add_argument("--motor-homeostasis", action="store_true",
                        help="compare native motor regulation with and without local cellular homeostasis")
    motors.add_argument("--sensory-adaptation", action="store_true",
                        help="compare motor regulation with and without local receptor adaptation")
    motors.add_argument("--recovery-depths", action="store_true",
                        help="compare native exclusion using one and two steps of feedback")
    motors.add_argument("--quorum-widths", action="store_true",
                        help="compare the native 15- and 22-microsecond quorum windows")
    motors.add_argument("--quorum-controls", action="store_true",
                        help="compare the native quorum window to frozen and random controls")
    parser.add_argument("--include-controls", action="store_true",
                        help="also audit frozen and random runs alongside motor adaptation")
    args = parser.parse_args()
    if args.include_controls and not args.motor_adaptation:
        parser.error("--include-controls requires --motor-adaptation")
    print(json.dumps(compare_checkpoints(
        args.guests, args.seed, args.at_step, motor_feedback=args.motor_feedback,
        motor_adaptation=args.motor_adaptation, include_controls=args.include_controls,
        cycle_control=args.cycle_control, motor_duration=args.motor_duration,
        motor_threshold=args.motor_threshold,
        quorum_window=args.quorum_window,
        quorum_widths=args.quorum_widths,
        quorum_recovery=args.quorum_recovery,
        recovery_depths=args.recovery_depths, motor_regulation=args.motor_regulation,
        motor_plasticity=args.motor_plasticity,
        motor_homeostasis=args.motor_homeostasis, sensory_adaptation=args.sensory_adaptation,
        quorum_feedback=args.quorum_feedback, quorum_controls=args.quorum_controls,
        from_step=args.from_step, wait_seconds=args.wait_seconds
    ), indent=2))


if __name__ == "__main__":
    main()
