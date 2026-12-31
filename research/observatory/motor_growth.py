"""Isolated native motor counterfactual at two sealed free01 checkpoints.

Run from research with python3 -B -m observatory.motor_growth ../../.nerva-runs/free01 --build
A child recording supplies only original images, physical feedback and replay checks.
The report counts emitted motor events and coactive cells per 50 ms
window. It makes no claim about decoded actions, their usefulness or learning.
"""

import argparse
import json
import os
import subprocess
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.build import RESEARCH, REVISION, build

from . import journal

TARGET = RESEARCH / "target/motor-growth"
EXAMPLE = TARGET / "release/examples" / ("motor_growth.exe" if os.name == "nt" else "motor_growth")


def evaluate(root, n, windows):
    parent = root / "guarded" / f"segment-{n:04d}"
    child = root / "guarded" / f"segment-{n + 1:04d}"
    old = journal.validated(parent)
    path = journal.native_input(parent, old, observer=root / "bin/observe")
    # Full journal hash required even when guest snapshot export is still pending.
    nxt = json.loads((child / "meta.json").read_bytes())
    if (
        Path(nxt["parent"]).parts[-2:] != parent.parts[-2:]
        or nxt["parent_hash"] != journal.fingerprint(parent / "meta.json")
        or nxt["journal_sha256"] != journal.fingerprint(child / "journal.jsonl")
        or nxt["binary"] != old["binary"]
        or nxt["config"] != old["config"]
        or nxt["config"].get("blocked_motion_inhibition") is not None
        or nxt["framework_revision"] != REVISION
        or not 1 <= windows <= nxt["steps"]
    ):
        raise ValueError("unverified continuation")
    start = old["native"]["offset"] * 50000 + 1
    pending = old["native"]["last_sent"]
    blocked = old["native"].get("last_blocked_motion")
    expected = []
    inputs = []
    known = {}
    with TemporaryDirectory() as work:
        for i, row in enumerate(islice(journal.entries(child), windows)):
            if (
                row["start"] != start + i * 50000
                or not row["identical"]
                or row["executed"] != pending
                or row.get("blocked_feedback") != blocked
            ):
                raise ValueError("unmatched history")
            key = row["image"]
            frame = Path(work) / (str(i) + ".ppm")
            if key not in known:
                journal.restore_frame(child, key, frame)
                known[key] = frame
            inputs.append(journal.observation(known[key], pending, blocked))
            expected.append([row["motor"], sum(g[0] for g in row["regions"][1:9])])
            pending, blocked = row["sent"], row.get("blocked_motion")
        if len(inputs) != windows:
            raise ValueError("incomplete input history")
        plan = {"checkpoint": str(path), "start": start, "inputs": inputs, "expected": expected}
        result = json.loads(subprocess.check_output([EXAMPLE], input=json.dumps(plan).encode()))
    if result["framework"] != REVISION or result["windows"] != windows:
        raise ValueError("unverified runtime")
    arms = result["arms"]
    baseline = arms["Original"]["silent"]
    for arm in arms.values():
        if arm["silent"] != baseline + arm["lost"] - arm["gained"]:
            raise ValueError("unmatched silent windows")
    if (
        abs(arms["Matched"]["mass"] - arms["Boost"]["mass"]) > 1e-5
        or arms["Split"]["mass"] != arms["Original"]["mass"]
    ):
        raise ValueError("unmatched weight budget")
    return result | {"checkpoint": old["native"]["sha256"], "journal": nxt["journal_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--windows", type=int, default=300)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        build(motor_growth=True, offline=True, test=True)
    report = {str(n): evaluate(args.root.resolve(), n, args.windows) for n in (3, 4)}
    journal.store(TARGET / "report.json", report)
    print(json.dumps(report))
