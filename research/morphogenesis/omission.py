"""Reproduce the prefix separately for each omitted motor event."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path

from observatory import journal
from generalization import native
from .study import BINARY, develop, read, margin


def run(seed, channel, bursts, source, output):
    record = json.loads(gzip.decompress((source / f"{seed}-left.json.gz").read_bytes()))
    with native.process(BINARY, None, None) as send:
        replay, step = develop(send, seed, "left", bursts, follow=True)
        if any(value != record[k] for k, value in replay.items()):
            raise ValueError("the training prefix changed")
        for i in range(channel):
            if step(motor=i, plastic=False) != record["after"][i]:
                raise ValueError("the probe prefix changed")
        blank = step(plastic=False)
    journal.store(output / f"{seed}-{channel}.json.gz", blank)
    return score(seed, channel, record, blank)


def score(seed, channel, record, blank):
    result = dict(seed=seed, channel=channel)
    for gate, limit in (("first", 2101), ("full", 16000)):
        def active(trial):
            return {i for t, i in trial["spikes"] if t < limit and 64 <= i < 192}

        impulse = active(record["after"][channel])
        wait = active(blank)
        result[gate + "_background"] = len(wait)
        result[gate + "_shared"] = len(impulse & wait)
        for label, cells in (("raw", impulse), ("added", impulse - wait)):
            for view, patterns in record["visual"].items():
                gap = margin([len(cells & set(p)) for p in patterns], channel)
                result[f"{gate}_{label}_{view}"] = int(gap > 0)
    return result


def study(folder, source, output):
    bursts = read(folder)
    output.mkdir(mode=0o700)
    keys = [(seed, channel) for seed in range(201, 217) for channel in range(4)]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda p: run(*p, bursts, source, output), keys))
    with (output / "omission.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    files = (BINARY, native.BINARY, Path(__file__), source / "meta.json", output / "omission.csv")
    journal.store(output / "meta.json", {p.name: journal.fingerprint(p) for p in files})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    study(args.folder, args.source, args.output)
