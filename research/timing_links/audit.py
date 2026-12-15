"""Recount archived strict paths from spike times without the simulation or analysis code."""

import csv
import gzip
from collections import Counter
from itertools import groupby
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent / "results"


def rows(folder, kind):
    with gzip.open(folder / f"{kind}.csv.gz", "rt") as fp:
        yield from csv.DictReader(fp)


def check(ok, key):
    if not ok:
        raise ValueError(f"Mismatch at {key}")


def judge(probes, groups, target, all16):
    def match(step, source, hop, mode):
        active = probes[step, source, target[source], mode][hop - 1]
        stage = source + hop
        right = stage * 4 + target[stage]
        n = (active & groups[right]).bit_count()
        cells = range(16) if all16 else range(stage * 4, stage * 4 + 4)
        return n >= 4 and all((active & groups[i]).bit_count() < n for i in cells if i != right)

    for view in ("clean", "omit"):
        for i in range(3):
            if match(0, i, 1, view) or match(i, i, 1, view):
                return False
            for k in range(i + 1, 5):
                if not match(k, i, 1, view) or not match(k, 0, i + 1, view):
                    return False
    return True


def audit(folder, n):
    clocks = {"point": (1500, 0), "window": (1500, 700)}
    if folder.name == "phase":
        clocks["shift"] = (1800, 700)
    cases = {(r["id"], r["clock"], int(r["cue"])): r for r in rows(folder, "cases")}
    check(len(cases) == n * len(clocks) * 4, "case count")
    different = Counter()
    for trial, batch in groupby(rows(folder, "probes"), key=lambda r: r["id"]):
        data = list(batch)
        check(len(data) == 133, trial)
        for clock, (period, radius) in clocks.items():
            probes = {}
            for r in data:
                key = int(r["step"]), int(r["start"]), int(r["cue"]), r["view"]
                check(key not in probes, (trial, key))
                spikes = [tuple(map(int, item.split(":"))) for item in r["events"].split()]
                check(len(spikes) == int(r["spikes"]), (trial, key))
                masks = []
                for hop in (1, 2, 3):
                    t = 1000 + period * hop
                    bits = sum(
                        1 << j for j in {j for us, j in spikes if t - radius <= us <= t + radius}
                    )
                    check(bits == int(r[f"{clock}_{hop}"], 16), (trial, key, clock))
                    masks.append(bits)
                probes[key] = masks
            for cue in range(4):
                r = cases.pop((trial, clock, cue))
                gen = Random(int(r["family"]))
                ports = gen.sample(range(256), 256)
                groups = [sum(1 << j for j in ports[i : i + 16]) for i in range(0, 256, 16)]
                target = [cue]
                for b in range(3):
                    expected = gen.sample(range(4), 4)[target[-1]]
                    target.append((expected + int(r["arm"] == f"swap{b}")) % 4)
                check(target[1:] == [int(r[k]) for k in "yzw"], trial)
                before = judge(probes, groups, target, False)
                check(before == int(r["strict_prior"]), (trial, clock, cue))
                if before != judge(probes, groups, target, True):
                    different[clock] += 1
    check(not cases, folder)
    print(f"{n} sessions checked. All-16 disagreements {dict(different)}")


if __name__ == "__main__":
    audit(ROOT, 640)
    audit(ROOT / "phase", 72)
