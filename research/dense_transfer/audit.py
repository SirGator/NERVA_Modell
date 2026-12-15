"""Recount strict paths from the saved spike masks, including exclusive-site checks."""

import csv
import gzip
from collections import Counter
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent / "results"


def rows(name):
    with gzip.open(ROOT / (name + ".csv.gz"), "rt") as fp:
        yield from csv.DictReader(fp)


def check(ok, key):
    if not ok:
        raise ValueError(f"Audit mismatch {key}")


def judge(probes, groups, run, target, all16):
    def match(step, start, hop, mode):
        active = probes[run, step, start, target[start], mode][hop - 1]
        stage = start + hop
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


def audit():
    probes = {}
    for p in rows("probes"):
        key = p["id"], int(p["step"]), int(p["start"]), int(p["cue"]), p["view"]
        check(key not in probes, key)
        probes[key] = None if p["missing"] else tuple(int(p[t], 16) for t in ("at1", "at2", "at3"))
    check(len(probes) == 156 * 133, "probe count")
    totals = Counter()
    seen = set()
    for r in rows("cases"):
        run, cue = r["id"], int(r["cue"])
        check((run, cue) not in seen, run)
        seen.add((run, cue))
        gen = Random(int(r["family"]))
        ports = gen.sample(range(256), 256)
        private = 16 - int(r["overlap"])
        groups = [sum(1 << j for j in ports[i : i + private]) for i in range(0, 256, 16)]
        target = [cue]
        for _ in range(3):
            target.append(gen.sample(range(4), 4)[target[-1]])
        check(target[1:] == [int(r[k]) for k in "yzw"], run)
        local = judge(probes, groups, run, target, False)
        check(local == int(r["strict_prior"]), (run, cue))
        if local != judge(probes, groups, run, target, True):
            totals[r["group"], r["overlap"], r["model"], r["arm"]] += 1
    check(len(seen) == 624, "case count")
    print("624 strict outcomes reconstructed. All-16 disagreements", dict(totals))


if __name__ == "__main__":
    audit()
