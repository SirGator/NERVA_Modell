"""Test bounded recovery with independent changes in context and motor layout."""

import argparse
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_recovery_live.study import MODES, controllers, live

SEEDS = {94551: ("a", "b"), 94552: ("b", "a")}
SLOTS = 12


def schedule(seed):
    x, y = SEEDS[seed]
    return tuple(("pattern", letter, swapped) for letter, swapped in
                 ((x, False), (y, False), (x, False), (x, True), (y, True), (y, False)))


def capture(binary, root):
    require(not root.is_relative_to(live.room.LAB.parent), "keep private files outside the repository")
    root.mkdir(mode=0o700)
    dependencies = live.provenance(binary)
    dependencies["motor_binary"] = dependencies.pop("durable_binary")
    dependencies.pop("durable_commit")
    dependencies["study"] = fingerprint(Path(__file__))
    dependencies["plan"] = fingerprint(Path(__file__).with_name("PLAN.md"))
    dependencies["live_study"] = fingerprint(Path(live.__file__))
    dependencies["controller"] = fingerprint(Path(controllers()["recovery"].choose.__code__.co_filename))
    results = []
    for seed in SEEDS:
        data = live.session(root, seed, binary, modes=MODES, controllers=controllers(),
                            schedule=schedule(seed), slots=SLOTS)
        runner.save(root / str(seed) / "observations.json.gz", data)
        results.append(data)
    runner.save(root / "observations.json.gz", {"provenance": dependencies, "sessions": results})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    capture(args.binary.resolve(strict=True), args.private.resolve())


if __name__ == "__main__":
    main()
