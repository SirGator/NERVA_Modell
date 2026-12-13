"""Descriptive decomposition after observing a lower character error and lower F1."""

import argparse
from itertools import product
from pathlib import Path
from .image import read, write, check


def changes(cases, face):
    left = cases[f"visual_{face}"]
    right = cases[f"level_{face}"]
    check([x["id"] for x in left] == [x["id"] for x in right], "wrong order")
    results = []
    for a, b in product([True, False], repeat=2):
        pairs = [
            (x, y)
            for x, y in zip(left, right, strict=True)
            if (x["reference_present"], y["reference_present"]) == (a, b)
        ]
        delta = [y["f1"] - x["f1"] for x, y in pairs]
        results.append(
            dict(
                both_channels=a,
                integrated=b,
                n=len(pairs),
                gained=sum(d > 0 for d in delta),
                lost=sum(d < 0 for d in delta),
                contribution=100 * sum(delta) / len(left),
                same_answer=sum(x["answer"] == y["answer"] for x, y in pairs),
            )
        )
    return results


def assess(directory, out):
    german = read(directory / "level/cases.json")
    mlqa = read(directory / "inter/cases.json")
    report = {f: changes(german if f != 12 else mlqa, f) for f in (0, 4, 11, 12)}
    write(out, report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("out", type=Path)
    assess(**vars(p.parse_args()))
