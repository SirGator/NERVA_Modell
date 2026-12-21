"""Measure the first effective motor action in two fresh offline guests."""

import argparse
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_live import study as live
from ..adaptive_layout_miss_replay.recovery import MissRecovery
from ..adaptive_layout_replay.recovery import Recovery

CASES = {94613: True, 94615: False}
SLOTS = 12
MODES = dict.fromkeys(("control", "global", "miss4", "miss3"), "local")


def schedule(seed):
    return [("pattern", "a", CASES[seed])]


def controllers():
    return {"global": Recovery(), "miss4": MissRecovery(), "miss3": MissRecovery(threshold=3)}


def capture(binary, root):
    require(not root.is_relative_to(live.room.LAB.parent), "keep private files outside the repository")
    root.mkdir(mode=0o700)
    dependencies = live.provenance(binary)
    dependencies["motor_binary"] = dependencies.pop("durable_binary")
    dependencies.pop("durable_commit")
    for path in (Path(__file__), Path(__file__).with_name("PLAN.md"), Path(live.__file__),
                 Path(MissRecovery.choose.__code__.co_filename),
                 Path(Recovery.choose.__code__.co_filename)):
        dependencies["sources"][path.name if path.name == "PLAN.md" else
                                str(path.relative_to(live.room.LAB))] = fingerprint(path)
    sessions = []
    for seed in CASES:
        data = live.session(root, seed, binary, modes=MODES, controllers=controllers(),
                            schedule=schedule(seed), slots=SLOTS)
        runner.save(root / str(seed) / "observations.json.gz", data)
        sessions.append(data)
    runner.save(root / "observations.json.gz", {"provenance": dependencies, "sessions": sessions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    capture(args.binary.resolve(strict=True), args.private.resolve())


if __name__ == "__main__":
    main()
