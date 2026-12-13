"""Cross only the target cells in the moving REST a7/d7 tests before paths diverge.

Use the archived NERVA_OBSERVER_BINARY. All result windows are one-based.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile

import numpy as np

from observatory import delay_pixels, journal, rate_audit, rest_audit, rest_test
from . import motor, replay

ARMS = "RFKZ"


@dataclass
class Original:
    path: Path
    config: dict
    rows: list
    points: list
    choices: list
    provenance: dict


def reproduce(path, work, stop):
    """Check all 24 decisions and the final state before using any intermediate state."""
    meta = journal.validated(path)
    journal.native_input(path, meta)
    parent = Path(meta["parent"])
    prior = journal.validated(parent)
    state = journal.native_input(parent, prior)
    pending = motor.initial_pending(parent, prior)
    measured = rest_audit.audit(path)["decisions"]
    rows = list(journal.entries(path))
    if not 1 <= stop <= len(rows) == len(measured) == 24:
        raise ValueError("invalid common prefix")
    points, choices = [], []
    for i in range(stop):
        points.append((state, pending))
        target = work/f"{i}.nvm"
        # No need to save again after the last possible fork.
        part = rows[i:i+1] if i+1 < stop else rows[i:]
        actual, pending, _, _ = replay.sequence(
            path, part, state, work/"camera.ppm", config=meta["config"], pending=pending, save=target)
        choices.extend(actual)
        state = target
    for recorded, choice in zip(measured, choices, strict=True):
        if (recorded["sent"] != choice["keys"] or recorded["motor"] != choice["counts"]
                or recorded["first_us"] != choice["first_us"]):
            raise ValueError("replayed motor decision differs from the event archive")
    if journal.fingerprint(state) != meta["native"]["sha256"]:
        raise ValueError("original trajectory did not reproduce the live state")
    source = dict(folder=path.name, journal=meta["journal_sha256"], windows=len(choices),
                  final=meta["native"]["sha256"], source=prior["native"]["sha256"])
    return Original(path, meta["config"], rows, points, choices, source)


def cross(left, right):
    """Each image supplies the other's target patch, preserving all other pixels."""
    if any(im.shape != (800, 1280, 3) or im.dtype != np.uint8 for im in (left, right)):
        raise ValueError("expected two full RGB desktops")
    diff = delay_pixels.differences(left, right, rest_test.GLYPH)
    if not diff["inside_roi"]:
        raise ValueError("target cells coincide")
    x, y, w, h = rest_test.GLYPH
    rect = np.s_[y:y+h, x:x+w]
    a, b = left.copy(), right.copy()
    a[rect], b[rect] = right[rect], left[rect]
    return a, b, diff


def images(pair, stop):
    swaps = [{}, {}]
    differences = []
    for i in range(stop):
        rgb = [np.asarray(rate_audit.frame(o.path, o.rows[i]["image"])) for o in pair]
        swaps[0][i], swaps[1][i], diff = cross(*rgb)
        differences.append(dict(window=i+1, **diff))
    return swaps, differences


def effect(original, other, start, stop, actual, *, allow_equal=False):
    """Classify a first change against both originals, including a change to silence."""
    end = start+len(actual)
    if not actual or end > stop:
        raise ValueError("invalid intervention length")
    old = original[start:end]
    split = original[stop-1]["keys"] != other[stop-1]["keys"]
    if (not split and (not allow_equal or stop != len(original) or stop != len(other))
            or any(a["keys"] != b["keys"] for a, b in zip(original[:stop-1], other[:stop-1]))):
        raise ValueError("incorrect split window")

    def first(field):
        return next((w for w, (a, b) in enumerate(zip(old, actual, strict=True), start+1)
                     if a[field] != b[field]), None)

    change = first("keys")
    if change != end and (change is not None or end != stop):
        raise ValueError("branch crossed its stopping boundary")
    matches = end == stop and actual[-1]["keys"] == other[end-1]["keys"]
    return dict(start=start+1, end=end, first_counts=first("counts"), first_time=first("first_us"),
                first_choice=change, matches_other=matches if split else None,
                original=old[-1], other=other[end-1], observed=actual[-1])


def summarize(trials):
    return dict(tested=len(trials), counts=sum(t["first_counts"] is not None for t in trials),
                timing=sum(t["first_time"] is not None for t in trials),
                immediate=sum(t["first_choice"] == t["start"] for t in trials),
                delayed=sum(t["first_choice"] is not None and t["first_choice"] > t["start"] for t in trials),
                matches_other=sum(t["matches_other"] for t in trials))


def direction(original, other, swaps, reverse, outside, work):
    stop = len(swaps)

    def test(replacements, positive=False):
        start = min(replacements)
        point, pending = original.points[start]
        actual, _, _, _ = replay.sequence(
            original.path, original.rows[start:stop], point, work/"camera.ppm", config=original.config,
            pending=pending, replacements=replacements)
        if positive and actual != other.choices[:stop]:
            raise ValueError("whole-cell crossover did not reconstruct its partner")
        return effect(original.choices, other.choices, start, stop, actual)

    # The reverse crossover also supplies the partner's background with our own glyph.
    full = test(swaps, positive=not outside)
    single = [test({i: swaps[i]}) for i in range(stop)]
    background = [test({i: reverse[i]}) for i in outside]
    return dict(**original.provenance, full=full, glyph=single, outside=background,
                summary=dict(glyph=summarize(single), outside=summarize(background)))


def audit(folders, report, jobs=1):
    paths = [Path(p).resolve() for p in folders]
    if len(paths) != 8:
        raise ValueError("expected a7/d7 pairs in RFKZ order")
    checks = rest_test.audit(paths, report)
    if tuple(checks["arms"]) != tuple(ARMS):
        raise ValueError("expected RFKZ order")
    stops = [record["first_output_change"] for record in checks["arms"].values()]
    if None in stops:
        raise ValueError("a pair never diverged")
    with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(max_workers=jobs) as pool:
        dirs = [Path(temp)/str(i) for i in range(len(paths))]
        for folder in dirs:
            folder.mkdir()
        originals = list(pool.map(reproduce, paths, dirs, [n for n in stops for _ in range(2)]))
        arms, pending = {}, {}
        for j, (label, stop) in enumerate(zip(ARMS, stops)):
            pair = originals[2*j:2*j+2]
            swaps, diffs = images(pair, stop)
            outside = [i for i, d in enumerate(diffs) if d["outside_roi"]]
            pending[label] = {word: pool.submit(direction, pair[i], pair[1-i], swaps[i],
                                                swaps[1-i], outside, dirs[2*j+i])
                              for i, word in enumerate(rest_test.WORDS)}
            arms[label] = dict(split=stop, differences=diffs)
        for label, tasks in pending.items():
            arms[label]["tests"] = {word: task.result() for word, task in tasks.items()}
    if checks != rest_test.audit(paths, report) or journal.fingerprint() != checks["calibration"]["binary"]:
        raise ValueError("sources changed during replay")
    tests = [test for arm in arms.values() for test in arm["tests"].values()]
    summary = {k: summarize([item for test in tests for item in test[k]]) for k in ("glyph", "outside")}
    return dict(calibration=checks["calibration"], glyph_xywh=rest_test.GLYPH, arms=arms, summary=summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=8)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 9))
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
