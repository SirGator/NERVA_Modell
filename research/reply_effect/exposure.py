"""TYPE early exposure. Use the partner's first 1, 2, 4 or 8 unedited desktops.

Only an initial prefix changes. Always stop at the first new output or
the limit of the original shared action history, including silence.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile

import numpy as np

from observatory import glyph_contrast, journal, rate_audit, rest_test
from . import glyph, replay


TASKS = tuple("Type just the first letter of "+word for word in ("a9", "d9"))
GEOMETRY = {10: (243, 81, 8, 17), 28: (663, 81, 22, 44)}
DURATIONS = (1, 2, 4, 8)


def validate(paths, report):
    metas = [journal.validated(path) for path in paths]
    points = metas[0]["document"]["steady_type"]
    if points not in GEOMETRY or any(m["document"]["steady_type"] != points or m["delay"] != .8
                                     or m["document"]["name"] != "Aufgabe.txt" for m in metas):
        raise ValueError("unexpected TYPE measurements")
    check = glyph_contrast.audit(paths, GEOMETRY[points], TASKS)
    arm = rest_test.ARMS.get(check["source"])
    if arm not in ("F", "K", "Z"):
        raise ValueError("expected F, K or Z")
    parent = Path(metas[0]["parent"])
    prior = journal.validated(parent)
    journal.native_input(parent, prior)
    calibration = rest_test.calibration(report)
    rest_test.practice(parent, prior, arm, calibration)
    return dict(arm=arm, points=points, calibration=calibration, check=check)


def run(original, other, stop, frames, length, camera):
    if length not in DURATIONS or length > stop:
        raise ValueError("exposure exceeds the original common history")
    state, pending = original.points[0]
    actual, _, _, _ = replay.sequence(
        original.path, original.rows[:stop], state, camera, config=original.config, pending=pending,
        replacements={i: frames[i] for i in range(length)})
    # Until the last swapped frame the result must be the partner's exact motor trajectory.
    if actual[:length] != other.choices[:length]:
        raise ValueError("unchanged partner prefix did not reproduce")
    result = glyph.effect(original.choices, other.choices, 0, stop, actual, allow_equal=True)
    return dict(exposed=length, **result)


def audit(folders, report, jobs=1):
    paths = [p.resolve() for p in folders]
    source = validate(paths, report)
    check = source["check"]
    stop = check["motor"]["checked_through"]
    durations = [n for n in DURATIONS if n <= stop]
    with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(max_workers=jobs) as pool:
        work = Path(temp)
        dirs = [work/word for word in ("a9", "d9")]
        for folder in dirs:
            folder.mkdir()
        # Every intervention starts before the first frame. No later saves are needed.
        pair = list(pool.map(glyph.reproduce, paths, dirs, [1, 1]))
        futures = []
        for i, original in enumerate(pair):
            other = pair[1-i]
            frames = [np.asarray(rate_audit.frame(other.path, row["image"]))
                      for row in other.rows[:max(durations)]]
            futures.append([pool.submit(run, original, other, stop, frames, n, dirs[i]/f"{n}.ppm")
                            for n in durations])
        tests = {dirs[i].name: dict(**pair[i].provenance, exposures=[task.result() for task in tasks])
                 for i, tasks in enumerate(futures)}
    if source != validate(paths, report):
        raise ValueError("TYPE source changed during replay")
    return dict(arm=source["arm"], points=source["points"], calibration=source["calibration"],
                checked_through=stop, split=check["motor"]["first_action"], tests=tests,
                first_images=check["windows"][0]["images"], glyph_xywh=check["glyph_xywh"],
                glyph_only=check["all_glyph_only"], outside=check["non_glyph_windows"],
                missing=check["missing_contrast"])


def summarize(reports):
    """Report each of the six pairs without pooling unequal observation horizons."""
    by_condition = {(r["points"], r["arm"]): r for r in reports}
    if len(reports) != 6 or set(by_condition) != {(p, k) for p in GEOMETRY for k in "FKZ"}:
        raise ValueError("expected exactly one recording pair per size and state")
    for p in GEOMETRY:
        if len({tuple(by_condition[p, k]["first_images"]) for k in "FKZ"}) != 1:
            raise ValueError("different initial images across training conditions")
    for k in "FKZ":
        if len({by_condition[p, k]["tests"][w]["source"] for p in GEOMETRY for w in ("a9", "d9")}) != 1:
            raise ValueError("different parent states across sizes")
    if any(r["calibration"] != reports[0]["calibration"] for r in reports):
        raise ValueError("inconsistent calibration")
    rows = []
    for _, report in sorted(by_condition.items()):
        stop = report["checked_through"]
        durations = [n for n in DURATIONS if n <= stop]
        tests = report["tests"]
        if any([s["exposed"] for s in t["exposures"]] != durations for t in tests.values()):
            raise ValueError("incomplete TYPE durations")
        for a, d in zip(tests["a9"]["exposures"], tests["d9"]["exposures"], strict=True):
            rows.append(dict(points=report["points"], arm=report["arm"], glyph_only=report["glyph_only"],
                             stop=stop, split=report["split"], exposed=a["exposed"],
                             changes=[a["first_choice"], d["first_choice"]],
                             matches=[a["matches_other"], d["matches_other"]]))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=2)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 9))
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
