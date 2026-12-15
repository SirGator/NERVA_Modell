"""Pair second-block learning with the same stimulation and a frozen continuation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path

from observatory import journal
from generalization import native
from .study import BINARY, PAIRS, develop, margin, read


def judge(trials, patterns, limit):
    def winner(i, trial):
        response = {n for t, n in trial["spikes"] if 64 <= n < 192 and t < limit}
        return margin([len(response.intersection(p)) for p in patterns], i) > 0
    return "".join("1" if winner(i, trial) else "0" for i, trial in enumerate(trials))


def pair(seed, reverse, bursts, reference, output):
    original = json.loads(gzip.decompress((reference / f"{seed}-left.json.gz").read_bytes()))
    patterns = original["visual"]["base"]
    previous = None
    rows = []
    order = "BA" if reverse else "AB"
    old, new = (slice(2, 4), slice(2)) if reverse else (slice(2), slice(2, 4))
    for frozen in (False, True):
        with native.process(BINARY, None, None) as send:
            r, step = develop(send, seed, "left", bursts, reverse=reverse, freeze_second=frozen)
            r["after"] = [step(motor=i, plastic=False) for i in range(len(PAIRS))]
        if not reverse and not frozen:
            for k in ("noise", "sensory", "a", "before", "b", "after"):
                if r[k] != original[k]:
                    raise ValueError(f"unmatched reference {k}")
        if frozen:
            if r["middle"] != r["end"]:
                raise ValueError("the frozen graph changed")
            for k in ("initial", "noise", "sensory", "a", "middle", "before"):
                if r[k] != previous[k]:
                    raise ValueError(f"unmatched first phase {k}")
            if [x["electrodes"] for x in r["b"]] != [x["electrodes"] for x in previous["b"]]:
                raise ValueError("unmatched stimulation")
        previous = r
        state = "fixed" if frozen else "active"
        journal.store(output / f"{seed}-{order}-{state}.json.gz", r)
        for gate, limit in (("first", 2101), ("full", 16000)):
            before = judge(r["before"], patterns, limit)
            after = judge(r["after"], patterns, limit)
            rows.append(dict(seed=seed, order=order, second=state, gate=gate,
                             before=before, after=after, learned=before[old].count("1"),
                             retained=sum(a == b == "1" for a, b in zip(before[old], after[old])),
                             acquired=sum(a == "0" and b == "1" for a, b in zip(before[new], after[new])),
                             all_four=int(after == "1111")))
    return rows


def study(folder, reference, output):
    output.mkdir(mode=0o700)
    bursts = read(folder)
    keys = [(seed, reverse) for seed in range(201, 217) for reverse in (False, True)]
    with ThreadPoolExecutor(4) as pool:
        rows = [r for pair_rows in pool.map(lambda p: pair(*p, bursts, reference, output), keys)
                for r in pair_rows]
    with (output / "retention.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    files = (BINARY, native.BINARY, Path(__file__), reference / "meta.json", output / "retention.csv")
    journal.store(output / "meta.json", {p.name: journal.fingerprint(p) for p in files})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    study(args.folder, args.reference, args.output)
