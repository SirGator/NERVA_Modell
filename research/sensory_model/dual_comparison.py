"""Pair complementary visual projections at fixed selection or fixed prediction."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read


def summary(x):
    data = {}
    for block in x["starts"].values():
        for label, record in block.items():
            path, order = label.rsplit("-", 1)
            totals = data.setdefault(path, Counter())
            times = record["masks"]
            a = times["96"]["first"]["correct"]

            def both(step, times=times, a=a):
                return a & times[step]["first"]["correct"] & times[step]["second"]["correct"]

            early, late = both("192"), both("288")
            totals.update(
                {
                    "early_" + order: early.bit_count(),
                    "late_" + order: late.bit_count(),
                    "gain": (late & ~early).bit_count(),
                    "loss": (early & ~late).bit_count(),
                    "old": times["288"]["first"]["correct"].bit_count(),
                    "new": times["288"]["second"]["correct"].bit_count(),
                }
            )
    return data


def comparison(x):
    differences = {}
    for k in ("segregated", "mixed", "blocks", "interleaved"):
        for changed in ("gate", "prediction"):
            c = Counter()
            for order in ["original", "flip"]:
                for block in x["starts"].values():
                    for side in ("a", "b"):
                        opposite = "b" if side == "a" else "a"
                        other = side if changed == "prediction" else opposite
                        a = block[f"{k}-{side}-same-{order}"]["masks"]
                        b = block[f"{k}-{other}-cross-{order}"]["masks"]
                        for t in a:
                            for field in ("correct", "internal", "transfer"):
                                c[f"{t}_{field}"] += sum(
                                    (a[t][j][field] ^ b[t][j][field]).bit_count()
                                    for j in ("first", "second")
                                )
            differences[f"{k}-{changed}"] = c
    return differences


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("estimates", type=Path)
    x = read(p.parse_args().estimates)
    for result in (summary(x), comparison(x)):
        for k, r in result.items():
            print(k, dict(r))
