"""Identify which of the two rules accounts for changes in joint correctness."""

from collections import Counter
from pathlib import Path

from sensory_organization.trials import read


def difference(x, group, control, *, crossed=False):
    if crossed and control != "old1":
        raise ValueError("the crossed experiment compares only the two registered schedules")
    changes = Counter()
    for n, rows in x["starts"].items():
        delta = 0
        for order in ("original", "flip"):
            prefix = f"{group}-{order}-"
            masks = [rows[prefix + arm]["masks"] for arm in ("old96", control)]
            initial = masks[0]["96"]["first"]["correct"]
            if initial != masks[1]["96"]["first"]["correct"]:
                raise ValueError("unmatched first lessons")
            a, b = [(r["384"]["first"]["correct"], r["384"]["second"]["correct"]) for r in masks]
            for label, won, lost in (("gained", a, b), ("lost", b, a)):
                both = initial & won[0] & won[1]
                for key, mask in (
                    ("old", ~lost[0] & lost[1]),
                    ("new", lost[0] & ~lost[1]),
                    ("both", ~(lost[0] | lost[1])),
                ):
                    count = (both & mask).bit_count()
                    changes[label + "_" + key] += count
                    delta += count if label == "gained" else -count
        registered = x["difference"][n][group]
        # The crossed study reports the single-example schedule first.
        if delta != (-registered if crossed else registered[control]):
            raise ValueError("inconsistent paired difference")
        changes["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
    for direction in ("gained", "lost"):
        total = sum(changes[direction + "_" + key] for key in ("old", "new", "both"))
        pair = x["totals"][group]
        if crossed:
            expected = pair["old96" if direction == "gained" else "old1"]["unique"]
        else:
            expected = pair[control][direction]
        if total != expected:
            raise ValueError("different number of changed cases")
    return dict(changes)


def form_effects(x):
    """Keep the original convention here. Gains refer to large blocks."""
    counts = Counter()
    for pair in ("ab", "de", "kn", "lp", "oq", "ts", "vz"):
        rates = difference(x, pair, "old1", crossed=True)
        counts.update(rates)
        yield pair, rates
    yield "all", dict(counts)


if __name__ == "__main__":
    data = read(Path(__file__).parent / "results/question-practice-estimates.json.gz")
    for group in ("novel", "uf"):
        for control in ("long", "old1", "new96"):
            print(group, control, difference(data, group, control))
    data = read(Path(__file__).parent / "results/question-forms-estimates.json.gz")
    for pair, row in form_effects(data):
        print(pair, "old96 relative to old1", row)
