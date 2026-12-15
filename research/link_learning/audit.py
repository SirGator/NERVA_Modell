"""Exploratory LR-0080 audit from masks alone. No imports from the trial pipeline."""

import csv
import gzip
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent / "results"
ARMS = ("learn", "frozen", "scramble", "break0", "break1", "break2", "swap1", "swap2")


def rows(folder, name):
    with gzip.open(folder / f"{name}.csv.gz", "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def check(condition, key):
    if not condition:
        raise ValueError(f"Audit mismatch {key}")


def strict_case(probes, run, groups, target, global_test):
    def match(step, start, depth, view):
        bits = probes[run, step, start, target[start], view][depth - 1]
        stage = start + depth
        right = 4 * stage + target[stage]
        score = (bits & groups[right]).bit_count()
        rivals = range(16) if global_test else range(4 * stage, 4 * stage + 4)
        return score >= 4 and all((bits & groups[j]).bit_count() < score for j in rivals if j != right)

    strict = True
    for view in ("clean", "omit"):
        for start in range(3):
            strict &= not match(0, start, 1, view)
            for step in range(start + 1, 5):
                strict &= match(step, start, 1, view)
                strict &= match(step, 0, start + 1, view)
    return strict


def audit(series, offset):
    folder = ROOT / series
    expected = {
        (f"{series}-{seed}-{family}-{arm}", cue)
        for seed, family, arm, cue in product(
            range(80501 + offset, 80509 + offset),
            range(8501 + offset, 8505 + offset),
            ARMS,
            range(4),
        )
    }
    probes = {}
    for p in rows(folder, "probes"):
        key = (p["id"], int(p["step"]), int(p["start"]), int(p["cue"]), p["view"])
        check(key not in probes, key)
        probes[key] = tuple(int(p[t], 16) for t in ("at1", "at2", "at3"))
    check(len(probes) == 256 * 133, series)

    totals = {arm: Counter() for arm in ARMS}
    for r in rows(folder, "cases"):
        run, arm, cue = r["id"], r["arm"], int(r["cue"])
        expected.remove((run, cue))
        check(run == f"{series}-{r['seed']}-{r['family']}-{arm}", run)
        rng = Random(int(r["family"]))
        order = rng.sample(range(256), 256)
        groups = [sum(1 << x for x in order[i : i + 16]) for i in range(0, 256, 16)]
        target = [cue]
        for b in range(3):
            index = rng.sample(range(4), 4)[target[-1]]
            target.append((index + int(arm == f"swap{b}")) % 4)
        check(target[1:] == [int(r[k]) for k in "yzw"], (run, cue))

        count = totals[arm]
        for global_test in (False, True):
            strict = strict_case(probes, run, groups, target, global_test)
            if not global_test:
                check(strict == int(r["strict"]), (run, cue, "strict"))
            else:
                count["different"] += int(strict != int(r["strict"]))
            count["strict16" if global_test else "strict4"] += int(strict)

        if arm == "learn":
            intact = probes[run, 4, 0, cue, "clean"][0]
            for label, y in (("cut", target[1]), ("sham", (target[1] + 1) % 4)):
                # Source activity at +1.5 ms in the intact probe, before blocking outputs.
                count[label] += (intact & groups[4 + y]).bit_count()
                check(probes[run, 4, 0, cue, label][0] == intact, (run, cue, label))
    check(not expected, series)
    for arm, c in totals.items():
        print(
            f"{series} {arm} strict4={c['strict4']}/128 strict16={c['strict16']}/128 different={c['different']}"
        )
    c = totals["learn"]
    print(f"{series} intact Y at +1.5 ms: cut={c['cut']}/2048 sham={c['sham']}/2048")


if __name__ == "__main__":
    audit("one", 0)
    audit("two", 10)
