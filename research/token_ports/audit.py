"""Recompute decision and structural controls with only the Python standard library."""
import argparse
import csv
import gzip
import lzma
from collections import Counter
from itertools import product
from math import isfinite
from pathlib import Path

ARMS = ("base", "paired", "random", "independent", "silent")


def rows(path):
    available = [(f, opener) for ext, opener in (("", open), (".gz", gzip.open), (".xz", lzma.open))
                 if (f := path.with_suffix(path.suffix + ext)).exists()]
    if not available:
        raise FileNotFoundError(path)
    if len(available) != 1:
        raise ValueError(f"duplicate archive for {path}")
    (source, opener), = available
    handle = opener(source, "rt", encoding="utf-8", newline="")
    with handle as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def structures(directory, seeds, arms, limit, width):
    conditions = set(product(seeds, range(width), arms))
    ports, contacts = {}, {}
    for r in rows(directory / "edges.tsv"):
        seed, swap, arm = key = int(r["seed"]), int(r["swap"]), r["arm"]
        ids = tuple(map(int, r["ports"].split(",")))
        require(len(set(ids)) == len(ids) == 2 * width and ports.setdefault(seed, ids) == ids,
                "changed port assignments")
        rounds = [tuple(tuple(map(int, edge.split(">"))) for edge in group.split(",") if edge)
                  for group in r["contacts_per_round"].removeprefix("-").split("/")]
        require(key not in contacts and (len(rounds) == limit if arm != "base" else rounds == [()]),
                "missing or repeated contact schedule")
        flat = [edge for batch in rounds for edge in batch]
        require(len(flat) == len(set(flat)) and all(i not in ids and j in ids for i, j in flat),
                "duplicate, self or invalid contact")
        per_round = [tuple(sorted(j for i, j in batch)) for batch in rounds]
        require(all(len(set(targets)) == len(targets) for targets in per_round), "receiver repeated")
        contacts[key] = per_round
    require(set(contacts) == conditions, "incomplete graph series")
    for seed, swap in product(seeds, range(width)):
        require(contacts[seed, swap, "random"] == contacts[seed, swap, "paired"], "unmatched budget")
    return ports, contacts


def audit(directory, seeds, arms=ARMS, limit=4, *, paired_baseline=False):
    conditions = set(product(seeds, range(2), arms))
    images = list(product(range(2), range(2, 8), (190, 235)))
    ports, contacts = structures(directory, seeds, arms, limit, 2)
    scores = {}
    for r in rows(directory / "results.tsv"):
        key = (int(r["seed"]), int(r["swap"]), r["arm"])
        frame = tuple(int(r[k]) for k in ("side", "omit", "light"))
        a = tuple(float(r[k]) for k in ("in0", "in1", "out0", "out1"))
        require(all(isfinite(v) and v >= 0 for v in a) and (key, frame) not in scores,
                "non-finite activity or repeated observation")
        scores[key, frame] = a
    require(set(scores) == set(product(conditions, images)), "incomplete frame grid")
    for seed, frame in product(seeds, images):
        for arm in (("silent",) if paired_baseline else ("base", "silent")):
            require(scores[(seed, 0, arm), frame] == scores[(seed, 1, arm), frame],
                    "symbol-free branch changed under relabeling")
    metrics = {}
    for pos, group in [(0, "input"), (2, "output")]:
        exposure, correct = Counter(), Counter()
        for seed, swap in product(seeds, range(2)):
            key = seed, swap, "paired"
            for frame in images:
                target = frame[0] ^ swap
                endpoint = ports[seed][pos + target]
                number = sum(endpoint in batch for batch in contacts[key])
                value = scores[key, frame][pos:pos+2]
                exposure[number] += 1
                correct[number] += value[target] > value[1 - target]
        print(group, "by new contacts", [(n, correct[n], exposure[n]) for n in sorted(exposure)])
        reversals = {}
        for arm in arms:
            counts = Counter()
            paired = []
            for seed in seeds:
                both = 0
                for frame in images:
                    hits = 0
                    for swap in range(2):
                        expected = frame[0] ^ swap
                        a = scores[(seed, swap, arm), frame][pos:pos+2]
                        correct = a[expected] > a[1 - expected]
                        hits += correct
                        counts["hit"] += correct
                        counts["tie"] += a[0] == a[1]
                        counts["silent"] += max(a) == 0
                    both += hits == 2
                paired.append(both)
            reversals[arm] = paired
            metrics[group, arm] = (sum(paired), counts["silent"])
            total = sum(len(batch) for k, sched in contacts.items() if k[2] == arm for batch in sched)
            print(group, arm, "edges", total, dict(counts), "both", sum(paired), paired)
        best = sum(reversals["paired"])
        wins = sum(a > b for a, b in zip(reversals["paired"], reversals["random"]))
        margin = best - max(sum(v) for k, v in reversals.items() if k != "paired")
        n = len(images) * len(seeds)
        print(group, "wins", wins, "margin", margin, "pass",
              best * 10 >= 7 * n and margin * 5 >= n and 5 * wins >= 4 * len(seeds))

    return metrics


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("directory", nargs="?", type=Path, default=Path(__file__).parent)
    audit(args.parse_args().directory, range(15001, 15011))
