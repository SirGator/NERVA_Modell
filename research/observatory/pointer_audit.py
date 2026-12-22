"""Reconstruct mouse selection and compare it with local readout controls."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from . import journal
from .exploration import observations
from .live import DESKTOP_MOVES, DESKTOP_POINTER

SPIKE_CREDIT = 16


def target(pointer, key):
    return tuple(min(32767, max(0, p + 1024*d))
                 for p, d in zip(pointer, DESKTOP_MOVES[key], strict=True))


def winner(pulses, pool, load=None):
    ranked = [(len(pulses[key])*SPIKE_CREDIT - (load or {}).get(key, 0), -min(pulses[key]), key)
              for key in pool if pulses[key]]
    ranked.sort(reverse=True)
    if not ranked or (len(ranked) > 1 and ranked[0][:2] == ranked[1][:2]):
        return None
    return ranked[0][2]


def audit(folder, first, windows, partial):
    if first < 0 or windows <= 0:
        raise ValueError("use a nonnegative start and a positive window count")
    meta = (json.loads((folder / "meta.json").read_text()) if partial else journal.validated(folder))
    if meta["mode"] not in ("desktop", "desktop-peak") or not meta["config"].get("split_desktop_motor"):
        raise ValueError("expected separate keyboard and mouse controls")
    if meta["config"].get("desktop_direction_regulation"):
        raise ValueError("use an archived single-mouse-competition reference")
    pointer = (16384, 16384)
    parent = None
    if meta["parent"] and not meta.get("new_environment"):
        parent = Path(meta["parent"])
        if journal.fingerprint(parent / "meta.json") != meta["parent_hash"]:
            raise ValueError("checkpoint parent changed")
        previous = journal.validated(parent)
        if previous.get("pointer") is None:
            raise ValueError("the parent has no absolute pointer position")
        pointer = tuple(previous["pointer"])
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
    sensory_and_core = sum(header["groups"][:9])
    keys = header["keys"]
    mouse = [key for key in keys if key in DESKTOP_POINTER]
    if set(mouse) != DESKTOP_POINTER:
        raise ValueError("missing mouse channels")

    def emitted(path, index):
        with gzip.open(path / "windows" / f"{index}.json.gz") as stream:
            data = json.load(stream)
        return [(t + 1, keys[cell - sensory_and_core]) for t, cell in data["events"]
                if sensory_and_core <= cell < sensory_and_core + len(keys)]

    if first > 0:
        pending = emitted(folder, first - 1)
    elif parent is not None:
        pending = emitted(parent, previous["observations"] - 1)
    else:
        pending = []
    summary = Counter()
    exact = Counter()
    readouts = {name: Counter() for name in ("direction-only", "recent-use", "recent-use-and-limit",
                                            "direction-with-limit")}
    loads = {cost: dict.fromkeys(mouse, 0) for cost in (0, 6)}
    for i, row in enumerate(observations(folder, partial)):
        if i >= first + windows:
            break
        physical, = ([key for key in row["sent"] if key in DESKTOP_POINTER] or [None])
        blocked = physical in DESKTOP_MOVES and target(pointer, physical) == pointer
        for load in loads.values():
            for key in load:
                load[key] = max(0, load[key] - 1)
        if i >= first:
            start, end = row["start"], row["end"]
            new = emitted(folder, i)
            pulses = dict((key, []) for key in mouse)
            for time, key in pending + new:
                if key in pulses and start <= time <= end:
                    pulses[key].append(time)
            pending = [(time, key) for time, key in new if time > end]
            counts = dict(zip(keys, row["motor"], strict=True))
            if any(len(pulses[key]) != counts[key] for key in mouse) or winner(pulses, mouse) != physical:
                raise ValueError(f"motor events do not reproduce the archived readout at {i}")
            reachable = {k for k in DESKTOP_MOVES if target(pointer, k) != pointer}
            support = max((counts[k] for k in reachable), default=0)
            summary["reachable_with_spikes"] += support > 0
            summary["reachable_tied_for_maximum"] += support > 0 and support == max(counts[k] for k in mouse)
            summary["blocked_directions"] += blocked
            summary["effective_directions"] += physical in reachable
            exact[physical or "wait"] += 1
            for name, candidate in (
                ("direction-only", winner(pulses, DESKTOP_MOVES)),
                ("recent-use", winner(pulses, mouse, loads[0])),
                ("recent-use-and-limit", winner(pulses, mouse, loads[6])),
                ("direction-with-limit", winner(pulses, DESKTOP_MOVES, loads[6])),
            ):
                if candidate in reachable:
                    readouts[name]["effective_directions"] += 1
                elif candidate in DESKTOP_MOVES:
                    readouts[name]["blocked_directions"] += 1
                readouts[name]["changed"] += candidate != physical
        for cost, load in loads.items():
            if physical:
                load[physical] = min(32, load[physical] + 3 + cost*blocked)
        if physical in DESKTOP_MOVES:
            pointer = target(pointer, physical)
    if sum(exact.values()) != windows:
        raise ValueError("requested windows were not recorded")
    return dict(first=first, windows=windows, recorded=exact, availability=summary, readouts=readouts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--windows", type=int, required=True)
    parser.add_argument("--partial", action="store_true", help="use fully written observations without a final save")
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2))
