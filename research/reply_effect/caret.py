"""Cross the two REST K glyphs with all three observed caret differences.

A bit is one for a visible caret, zero for an empty insertion point.
Trajectories end at the first deviation from the common recorded prefix.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
import tempfile

import numpy as np

from observatory import journal, rest_test
from . import glyph, replay


WINDOWS = (11, 14, 21)
STOP = 22
FACTORS = ("glyph", "caret11", "caret14", "caret21")


def controls(pair):
    """Require a stable target patch and only a one-column caret at each insertion point."""
    swaps, diffs = glyph.images(pair, STOP)
    if [d["window"] for d in diffs if d["outside_roi"]] != list(WINDOWS):
        raise ValueError("unexpected background change")
    x, y, w, h = rest_test.GLYPH
    for side, original in enumerate(pair):
        rect = np.s_[y:y+h, x:x+w]
        # Each crossed image has the partner glyph and this side's background.
        for i, image in swaps[side].items():
            if not np.array_equal(image[rect], swaps[side][0][rect]):
                raise ValueError("target glyph changed during playback")
            if i+1 not in WINDOWS:
                continue
            column = x+w*(len(rest_test.WORDS[side])+sum(len(r["sent"]) for r in original.rows[:i]))
            check_caret(image, column, y, h, diffs[i], visible=bool(side))
    return swaps, diffs


def check_caret(rgb, column, y, height, diff, visible):
    if (diff["outside_roi"] != height
            or diff["outside_xyxy_exclusive"] != [column, y, column+1, y+height]
            or not np.all(rgb[y:y+height, column] == (13 if visible else 255))
            or not np.all(rgb[y:y+height, column+1] == 255)):
        raise ValueError("difference is not the expected insertion caret")


def run(bits, pair, swaps, work):
    side = bits[0]
    original = pair[side]
    replacements = {w-1: swaps[1-side][w-1] for w, bit in zip(WINDOWS, bits[1:], strict=True)
                    if bit != side}
    actual = original.choices[:STOP]
    if replacements:
        start = min(replacements)
        point, pending = original.points[start]
        frame = work/("".join(map(str, bits))+".ppm")
        changed, _, _, _ = replay.sequence(original.path, original.rows[start:STOP], point, frame,
                                           config=original.config, pending=pending, replacements=replacements)
        actual = actual[:start]+changed
    effect = glyph.effect(original.choices, pair[1-side].choices, 0, STOP, actual)
    return dict(word=rest_test.WORDS[side], caret=list(bits[1:]), end=effect["end"],
                first_choice=effect["first_choice"], observed=effect["observed"])


def contrasts(trials):
    """Count unique reachable pairs. Ignore all bit choices after their common horizon."""
    totals = {}
    for j, (name, at) in enumerate(zip(FACTORS, (1, *WINDOWS), strict=True)):
        seen = {}
        for bits, left in trials.items():
            if bits[j]:
                continue
            right = trials[bits[:j]+(1,)+bits[j+1:]]
            end = min(left["end"], right["end"])
            changed = left["end"] != right["end"] or left["observed"]["keys"] != right["observed"]["keys"]
            if end < at:
                if changed:
                    raise ValueError("difference preceding intervention")
                continue
            prefix = bits[:1+sum(w <= end for w in WINDOWS)]
            outcome = end, changed
            if seen.setdefault(prefix, outcome) != outcome:
                raise ValueError("future input changed an earlier contrast")
        changes = sum(changed for _, changed in seen.values())
        totals[name] = dict(reached=len(seen), changed=changes)
    return totals


def audit(folders, report, jobs=1):
    paths = [p.resolve() for p in folders]
    source = rest_test.audit(paths, report)
    if tuple(source["arms"]) != ("K",) or source["arms"]["K"]["first_output_change"] != STOP:
        raise ValueError("expected REST K, a7 then d7")
    with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(max_workers=jobs) as pool:
        work = Path(temp)
        dirs = [work/word for word in rest_test.WORDS]
        for folder in dirs:
            folder.mkdir()
        pair = list(pool.map(glyph.reproduce, paths, dirs, [STOP, STOP]))
        swaps, diffs = controls(pair)
        tasks = {bits: pool.submit(run, bits, pair, swaps, work) for bits in product(range(2), repeat=4)}
        trials = {bits: task.result() for bits, task in tasks.items()}
    if source != rest_test.audit(paths, report) or journal.fingerprint() != source["calibration"]["binary"]:
        raise ValueError("sources changed during replay")
    return dict(calibration=source["calibration"], inputs=[o.provenance for o in pair],
                windows=WINDOWS, stop=STOP, differences=diffs, contrasts=contrasts(trials),
                trials=list(trials.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=2)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 9))
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
