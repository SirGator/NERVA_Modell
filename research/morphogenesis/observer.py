"""Six-way retrieval with the previous competitive observer and the fixed input."""
import argparse
import csv
from math import hypot
from pathlib import Path

from generalization import native
from .capture import KEYS
from .study import PAIRS, TEST, read


def codes(bursts, plastic):
    # Same thresholds and pairing as in generalization.optics, four exposed
    # characters. The two test views and the two novel keys never train.
    with native.process(native.BINARY, None, None) as send:
        for k in PAIRS:
            send("onset", input=bursts["base", k], threshold=.99, plastic=True)
        for v in ("zoom", "font"):
            for k in PAIRS:
                send("onset", input=bursts["base", k], threshold=.75, plastic=plastic)
                send("follow", input=bursts[v, k], plastic=plastic)
        return {key: send("probe", input=burst)["activation"] for key, burst in bursts.items()}


def cosine(a, b):
    norm = hypot(*a) * hypot(*b)
    return sum(x*y for x, y in zip(a, b, strict=True)) / norm if norm else 0.


def compare(folder, output):
    rows = []
    for view in ("keyboard", "cursor"):
        bursts = read(folder / f"{view}.json")
        raw = {key: [v.get(str(i), 0) for i in range(2048)] for key, v in bursts.items()}
        for name, response in (("channels", raw), ("initial", codes(bursts, False)),
                               ("paired", codes(bursts, True))):
            for test in TEST:
                for k in KEYS:
                    query = response[test, k]
                    gap = cosine(query, response["base", k]) - max(
                        cosine(query, response["base", j]) for j in KEYS if k != j)
                    rows.append(dict(input=view, arm=name, presentation=test, key=k,
                                     correct=int(gap > 1e-10), gap=round(gap, 8)))
    with output.open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    compare(args.folder, args.output)
