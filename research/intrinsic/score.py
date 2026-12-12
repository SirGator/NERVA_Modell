"""Descriptive paired scores for the pattern room. No model or guest access.

The two assignments, halves and individual windows are repeated observations.
Each group pools two paired seeds. Sequences never cross a trial boundary.
"""
import argparse
from hashlib import sha256
from itertools import groupby, pairwise
import json
from pathlib import Path


ARMS = ("frozen", "pair", "rate", "hippo", "random")
SEEDS = (71, 73)
GROUPS = [(arm, n) for arm in ARMS for n in ((0,) if arm == "random" else (128, 256))]
SLOTS = 64
PERIODS = {"first": slice(0, 32), "second": slice(32, 64), "all": slice(0, 64)}


def trials(rows):
    """Use the declared assignment on every row, irrespective of trial order."""
    plan = {(arm, n, seed, cycle) for arm, n in GROUPS for seed in SEEDS for cycle in "ad"}
    if len(rows) != len(plan)*SLOTS:
        raise ValueError("expected 36 complete trials of 64 slots")
    runs = {}
    current = None
    for i, row in enumerate(rows):
        trial, slot = divmod(i, SLOTS)
        if any(type(row.get(k)) is not int for k in ("i", "trial", "slot", "seed", "cells")) or (
                row["i"], row["trial"], row["slot"]) != (i, trial, slot):
            raise ValueError(f"unexpected trial or slot at row {i}")
        key = (row["arm"], row["cells"], row["seed"], row["cycle"])
        if slot == 0:
            if key not in plan or key in runs:
                raise ValueError(f"unexpected or duplicate condition at trial {trial}")
            runs[key] = []
            current = key
        if key != current:
            raise ValueError(f"condition changed within trial {trial}")
        if row["sent"] not in ([], ["a"], ["d"]):
            raise ValueError(f"invalid action at row {i}")
        motor = row["motor"]
        counts = isinstance(motor, list) and len(motor) == 2 and all(type(x) is int and x >= 0 for x in motor)
        if not (motor is None if row["arm"] == "random" else counts):
            raise ValueError(f"invalid motor record at row {i}")
        runs[key].append(row)
    return runs


def sequence(keys):
    """A rest breaks a consecutive run. The press-only version drops rests first."""
    switches = sum(a != b for a, b in pairwise(keys) if a and b)
    longest = max((sum(1 for _ in group) for key, group in groupby(keys) if key), default=0)
    return switches, longest


def side(runs):
    actions = [[r["sent"][0] if r["sent"] else None for r in run] for run in runs]
    flat = [key for path in actions for key in path]
    adjacent = [sequence(path) for path in actions]
    pressed = [sequence([k for k in path if k]) for path in actions]
    motors = [r["motor"] for run in runs for r in run]
    motor = None
    if motors[0] is not None:
        motor = dict(a=sum(a for a, d in motors), d=sum(d for a, d in motors),
                     no_impulses=motors.count([0, 0]),
                     positive_ties=sum(a == d > 0 for a, d in motors),
                     silent_positive_ties=sum(a == d > 0 and not key
                                              for (a, d), key in zip(motors, flat, strict=True)))
    return dict(a=flat.count("a"), d=flat.count("d"), silent=flat.count(None),
                switches=sum(s for s, _ in pressed), longest=max(n for _, n in pressed),
                adjacent_switches=sum(s for s, _ in adjacent), longest_consecutive=max(n for _, n in adjacent),
                motor=motor)


def period(pairs, span):
    """Left is A cyclic, right is D cyclic. Compare matching slots within seed."""
    left = [pair[0][span] for pair in pairs]
    right = [pair[1][span] for pair in pairs]
    a, d = side(left), side(right)
    matched = [(x, y) for l, r in zip(left, right, strict=True) for x, y in zip(l, r, strict=True)]
    n = len(matched)
    cycle, random = a["a"]+d["d"], a["d"]+d["a"]
    delta = a["a"]-d["a"]
    changed = sum(x["sent"] != y["sent"] for x, y in matched)
    motor = None
    if a["motor"] is not None:
        different = sum(x["motor"] != y["motor"] for x, y in matched)
        same = sum(x["motor"] == y["motor"] and x["sent"] != y["sent"] for x, y in matched)
        motor = dict(different_slots=different, same_counts_different_choice=same,
                     different_counts_same_choice=different-(changed-same),
                     l1=sum(abs(i-j) for x, y in matched for i, j in zip(x["motor"], y["motor"], strict=True)))
    return dict(cycle_a=a, cycle_d=d, slots_per_assignment=n, a_difference=delta, a_effect=delta/n,
                cycle_presses=cycle, random_presses=random, slots=2*n,
                preference_sum=cycle-random, preference=(cycle-random)/(2*n),
                different_actions=changed, motor=motor)


def comparison(pairs):
    """Require both inequalities in every matched seed/size pair for the full trial."""
    frozen = {(r["seed"], r["cells"]): r for r in pairs if r["arm"] == "frozen"}
    result = {}
    for arm in ("pair", "rate", "hippo"):
        tests = []
        for r in pairs:
            if r["arm"] != arm:
                continue
            ref = frozen[r["seed"], r["cells"]]
            value, baseline = r["all"]["preference"], ref["all"]["preference"]
            tests.append(dict(seed=r["seed"], cells=r["cells"], preference=value, frozen=baseline,
                              difference=value-baseline, positive_and_above_frozen=value > 0 and value > baseline))
        result[arm] = dict(comparisons=tests, consistent=all(t["positive_and_above_frozen"] for t in tests))
    return result


def periods(pairs):
    scores = {k: period(pairs, span) for k, span in PERIODS.items()}
    scores["preference_change"] = scores["second"]["preference"] - scores["first"]["preference"]
    return scores


def evaluate(rows):
    runs = trials(rows)
    pairs, groups = [], []
    for arm, cells in GROUPS:
        block = []
        for seed in SEEDS:
            matched = tuple(runs[arm, cells, seed, k] for k in "ad")
            block.append(matched)
            pairs.append(dict(arm=arm, cells=cells, seed=seed, trials=[r[0]["trial"] for r in matched],
                              traces=["".join((r["sent"] or ["-"])[0] for r in run) for run in matched],
                              **periods([matched])))
        groups.append(dict(arm=arm, cells=cells, seeds=SEEDS, **periods(block)))
    return dict(rows=len(rows), definitions=dict(
        trials="Zero-based IDs in cycle_a, cycle_d order. Each group pools the same two seeds.",
        a_effect="A presses in cycle_a minus A presses in cycle_d, divided by slots per assignment.",
        preference="Cycle presses minus random-side presses, divided by all slots including rests.",
        preference_change="Second-half preference minus first-half preference.",
        consistent="Positive full-trial preference strictly above frozen for both seeds at both sizes.",
        switches="Opposite successive presses ignoring rests. Adjacent switches require consecutive slots.",
        longest="Longest same-key press run ignoring rests. Consecutive runs end at rest.",
        motor="A and D impulse counts. Null denotes the external random control.",
        scope="Descriptive paired observations only. Slots, halves and assignments are dependent."),
        primary=comparison(pairs), groups=groups, pairs=pairs)


def audit(folder):
    meta = json.loads((folder/"meta.json").read_text())
    raw = (folder/"journal.jsonl").read_bytes()
    digest = sha256(raw).hexdigest()
    hashes = [meta.get("journal_sha256"), meta.get("hashes", {}).get("journal.jsonl")]
    if not meta.get("completed") or digest not in hashes or any(h not in (None, digest) for h in hashes):
        raise ValueError("incomplete or changed journal")
    rows = [json.loads(line) for line in raw.splitlines()]
    plan = [[r[k] for k in ("arm", "seed", "cells", "cycle")] for r in rows[::SLOTS]]
    if meta.get("protocol", "I01") != "I01" or meta.get("steps", SLOTS) != SLOTS or meta.get("plan", plan) != plan:
        raise ValueError("unexpected protocol or recorded plan")
    return dict(journal_sha256=digest, **evaluate(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2, allow_nan=False))
