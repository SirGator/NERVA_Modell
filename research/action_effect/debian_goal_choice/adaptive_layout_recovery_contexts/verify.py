"""Audit the live context/layout crossing and replay the recorded responses."""

import argparse
import json
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_live.verify import verify_session
from . import study

RESULTS = Path(__file__).with_name("results")


def audit(bundle, binary=None, private=None):
    if binary is not None:
        require(fingerprint(binary) == bundle["provenance"]["motor_binary"], "wrong motor executable")
    refs = study.live.room.reference()
    require([data["seed"] for data in bundle["sessions"]] == list(study.SEEDS), "wrong seed set")
    sessions = []
    for data in bundle["sessions"]:
        seed = data["seed"]
        frames = None if private is None else private / str(seed) / "frames"
        sessions.append(verify_session(data, refs, binary, frames, schedule=study.schedule(seed),
                                       slots=study.SLOTS, modes=study.MODES, controllers=study.controllers()))
    totals = []
    for phase in range(len(sessions[0]["phases"])):
        arms = {}
        for arm in study.MODES:
            panels = [session["phases"][phase]["arms"][arm] for session in sessions]
            arms[arm] = {field: sum(panel[field] for panel in panels) for field in
                         ("visible", "autonomous_visible", "last_half_autonomous_visible", "wait")}
            arms[arm]["interventions"] = sum(len(panel["interventions"]) for panel in panels)
        totals.append(arms)
    measure = "last_half_autonomous_visible"
    gate = all(
        totals[phase]["recovery"][measure] >= 9 and
        totals[phase]["recovery"][measure] > totals[phase]["control"][measure]
        for phase in (3, 5)
    )
    return {"criterion_met": gate, "aggregate": totals, "sessions": sessions}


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
