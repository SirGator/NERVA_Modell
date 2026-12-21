"""Audit screening and physical outcomes, with optional native and RGB replay."""

import argparse
import json
from itertools import groupby, product
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_live.verify import verify_session
from . import study

RESULTS = Path(__file__).with_name("results")


def audit_screen(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    require([(seed, swapped) for seed, swapped, _ in rows] ==
            list(product(range(94600, 94664), (False, True))), "wrong screening grid")
    selected = {}
    longest = 0
    eligible = 0
    for seed, swapped, trace in rows:
        require(1 <= len(trace) <= 16 and (len(trace) == 16 or trace[-1][1])
                and not any(entry[1] for entry in trace[:-1]), "wrong screen termination")
        for record, streak in groupby(trace):
            if record[0] in ("a", "b") and record[1:] == [False, False]:
                longest = max(longest, sum(1 for _ in streak))
        first = trace[0]
        if first[0] in ("a", "b") and first[1:] == [False, False]:
            count = next((index for index, record in enumerate(trace) if record != first), len(trace))
            if count == 4 and len(trace) == 5 and trace[-1][1:] == [True, True]:
                eligible += 1
                selected.setdefault(swapped, seed)
    require({seed: swapped for swapped, seed in selected.items()} == study.CASES,
            "guest seed selection differs from the screen")
    return {"cases": len(rows), "longest_pre_effect_miss_streak": longest, "eligible": eligible,
            "selected": {str(seed): swapped for seed, swapped in study.CASES.items()}}


def audit(bundle, binary=None, private=None):
    if binary is not None:
        require(fingerprint(binary) == bundle["provenance"]["motor_binary"], "wrong motor executable")
    refs = study.live.room.reference()
    require([data["seed"] for data in bundle["sessions"]] == list(study.CASES), "wrong guest seeds")
    sessions = []
    for data in bundle["sessions"]:
        seed = data["seed"]
        frames = None if private is None else private / str(seed) / "frames"
        summary = verify_session(data, refs, binary, frames, schedule=study.schedule(seed),
                                 slots=study.SLOTS, modes=study.MODES, controllers=study.controllers())
        panels = summary["phases"][0]["arms"]
        for arm, panel in panels.items():
            rows = [row for row in data["records"] if row["arm"] == arm]
            panel["first_effect_index"] = next(
                (row["index"] for row in rows if row["outcome"]["pixels"] > 0), None
            )
            panel["first_native_effect_index"] = next(
                (row["index"] for row in rows if row["outcome"]["pixels"] > 0
                 and row["outcome"]["action"] == row["proposal"]["action"]), None
            )
        sessions.append(summary)
    return {"screen": audit_screen(RESULTS / "screen.jsonl"), "sessions": sessions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--binary", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    summary = audit(runner.load(args.archive), args.binary, args.private)
    if args.write is not None:
        runner.save(args.write, summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
