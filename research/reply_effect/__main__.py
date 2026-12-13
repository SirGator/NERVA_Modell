"""Replay I, K, X, D and B (in that order) from a common PACED checkpoint.

Set NERVA_OBSERVER_BINARY to the archived observer. Writes JSON to stdout.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from observatory import journal, paced_test, sensory_test
from .replay import ARMS, CHANGES, replay


def summary(events):
    seen = [e for e in events if e["journal_index"] is not None]
    stats = dict(replies=len(events), tested=len(seen), missing=len(events)-len(seen),
                 fallback=sum(e["fallback"] for e in events))
    for mode in CHANGES:
        stats[mode] = dict(
            sensory=sum(e[mode]["sensory_changed"] for e in seen),
            core=sum(e[mode]["core_changed"] for e in seen),
            motor=sum(e[mode]["first_motor"] == e["journal_index"] for e in seen),
            choice=sum(e[mode]["first_choice"] == e["journal_index"] for e in seen),
            through_next_post=sum(e[mode]["first_choice"] is not None for e in seen))
    return stats


def audit(folders, jobs=1):
    paths = [Path(p).resolve() for p in folders]
    if len(paths) != len(ARMS) or len(set(paths)) != len(ARMS):
        raise ValueError(f"expected distinct folders in {ARMS} order")
    parent = sensory_test.parent_of(paths[0])
    prior, start = paced_test.phase(parent, "interactive")
    room = prior["social"]
    if (room.get("teaching", "dialogue") != "dialogue" or room["min_reply_ms"] != 1200
            or any(sensory_test.parent_of(p) != parent for p in paths)):
        raise ValueError("expected the same first dialogue in all five arms")
    journal.native_input(parent, prior)

    def run(label, path):
        result = replay(path, label, parent, prior)
        events = result["events"]
        result["summary"] = summary(events)
        if label == "X":
            # Group by the original turn number, even with missing visibility.
            result["first_eight"] = summary(events[:8])
            result["later"] = summary(events[8:])
        return result

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        arms = dict(zip(ARMS, pool.map(run, ARMS, paths), strict=True))
    if journal.fingerprint() != prior["binary"] or journal.validated(parent) != prior:
        raise ValueError("observer or parent changed during replay")
    journal.native_input(parent, prior)
    return dict(binary=prior["binary"], source=start, arms=arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=len(ARMS), metavar=tuple(ARMS))
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, len(ARMS)+1))
    args = parser.parse_args()
    print(json.dumps(audit(args.folders, args.jobs), indent=2, allow_nan=False))
