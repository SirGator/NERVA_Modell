"""Read-only score for the four repeated instructions after corrected practice.

One-based windows. Candidate and physical traces use '-' for silence.
Window 8 is scored even when silent. The independent random reference has
no silence. The real branches share a checkpoint and are dependent.
"""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

from . import delay_pixels, delayed, journal

LOOK = delay_pixels.LOOK
RELEASES = (LOOK, 2*LOOK, 3*LOOK)


def random_reference():
    hits = {"".join(keys): delayed.quartet([[k] for k in keys])["hits"]
            for keys in product("ad", repeat=4)}
    histogram = Counter(hits.values())
    return dict(model="independent uniform A/D at window 8, no silence",
                sequences=len(hits), hits=hits,
                histogram={str(k): histogram[k] for k in range(5)})


def score(rows, goal):
    if (len(rows) != RELEASES[-1] or goal not in ("a", "d")
            or any(r["keys"] not in ([], ["a"], ["d"])
                   or r["sent"] != (r["keys"] if i in RELEASES else [])
                   for i, r in enumerate(rows, 1))):
        raise ValueError("unexpected candidates or physical release")
    taps = [(i, r["sent"][0]) for i, r in enumerate(rows, 1) if r["sent"]]
    first = rows[LOOK-1]["sent"]
    single = len(taps) == 1 and taps[0][1] == goal
    candidates = sum(bool(r["keys"]) for r in rows)

    def trace(field):
        return "".join(r[field][0] if r[field] else "-" for r in rows)

    return dict(goal=goal, candidate_trace=trace("keys"), sent_trace=trace("sent"),
                candidates=candidates, withheld=candidates-len(taps), presses=len(taps),
                first_press_window=taps[0][0] if taps else None,
                pressed_at_8=bool(first), correct_at_8=first == [goal],
                single_correct=single, single_correct_at_8=single and bool(first),
                single_correct_late=single and not first)


def series(branches, corrected):
    pixels = delay_pixels.audit(branches)  # checks the task order, parent, clock and physical log
    parent = Path(journal.validated(branches[0])["parent"])
    source = journal.validated(parent)
    if source["config"].get("rate_correction", False) is not corrected:
        raise ValueError("unexpected rate correction setting at source")
    histories = [list(journal.entries(p)) for p in branches]
    if any(r["identical"] is not True for rows in histories for r in rows):
        raise ValueError("observer twin mismatch")
    results = [dict(branch=p.name, task=task, **score(rows, task[-1]))
               for p, task, rows in zip(branches, delay_pixels.TEXTS, histories, strict=True)]
    totals = {field: sum(r[field] for r in results)
              for field in ("candidates", "withheld", "presses", "pressed_at_8", "correct_at_8",
                            "single_correct", "single_correct_at_8", "single_correct_late")}
    physical = {str(n): delayed.quartet([h[n-1]["sent"] for h in histories]) for n in RELEASES}
    pairs = [dict(branches=p["branches"], all_glyph_only=p["all_glyph_only"],
                  missing_contrast=p["missing_contrast"], non_glyph_windows=p["non_glyph_windows"],
                  changed_pixels=[w["difference"]["changed"] for w in p["windows"]],
                  outside_glyph=[w["difference"]["outside_roi"] for w in p["windows"]])
             for p in pixels["pairs"]]
    summary = dict(rate_correction=corrected, source_checkpoint=pixels["source_checkpoint"],
                   pending=pixels["pending"], journals=pixels["journals"], pairs=pairs,
                   all_glyph_only=all(p["all_glyph_only"] for p in pairs),
                   totals=totals, releases=physical, branches=results)
    return summary, histories


def audit(branches, baseline=None):
    report, current = series(branches, True)
    report["random_reference"] = random_reference()
    if baseline is not None:
        report["baseline"], previous = series(baseline, False)
        comparisons = []
        for p, a, b in zip(branches, current, previous, strict=True):
            different = [i for i, (x, y) in enumerate(zip(a[:LOOK], b[:LOOK], strict=True), 1)
                         if x["image"] != y["image"]]
            comparisons.append(dict(branch=p.name, matching=LOOK-len(different), different=different))
        report["prefix_frames"] = comparisons
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branches", type=Path, nargs=4)
    parser.add_argument("--baseline", type=Path, nargs=4)
    args = parser.parse_args()
    print(json.dumps(audit(args.branches, args.baseline), indent=2, allow_nan=False))
