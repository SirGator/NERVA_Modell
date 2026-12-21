"""Test the replay-derived recovery rule in independent offline Debian guests."""

import argparse
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_live import study as live
from ..adaptive_layout_replay import recovery

SEEDS = {94541: "a", 94542: "b"}
MODES = {"control": "local", "recovery": "local"}


def controllers():
    return {"recovery": recovery.Recovery()}


def capture(binary, root):
    require(not root.is_relative_to(live.room.LAB.parent), "keep private files outside the repository")
    root.mkdir(mode=0o700)
    dependencies = live.provenance(binary)
    dependencies["motor_binary"] = dependencies.pop("durable_binary")
    dependencies.pop("durable_commit")
    dependencies["study"] = fingerprint(Path(__file__))
    dependencies["plan"] = fingerprint(Path(__file__).with_name("PLAN.md"))
    dependencies["live_study"] = fingerprint(Path(live.__file__))
    dependencies["controller"] = fingerprint(Path(recovery.__file__))
    results = []
    for seed, letter in SEEDS.items():
        data = live.session(root, seed, binary, letter=letter, modes=MODES, controllers=controllers())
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
