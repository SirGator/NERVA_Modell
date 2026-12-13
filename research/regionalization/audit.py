"""Export integer intervention results to ReplayRegionalization.lean."""

import argparse
from pathlib import Path
from .report import load
from .trial import MODES, SEEDS, SIZES, ensure


def export(scores, destination, independent=False):
    data = load(scores, independent)
    with destination.open("x") as f:
        for i, m in enumerate(MODES):
            for seed in SEEDS:
                for n in SIZES:
                    row = data[seed, n, m]
                    values = [[0] * 4 for _ in range(4)]
                    present = [0] * 4
                    for lesion in row["lesions"]:
                        family = lesion["family"]
                        ensure(not present[family], "duplicate")
                        present[family] = 1
                        nums = [64 * v for v in lesion["transmission"]]
                        ensure(all(v == round(v) for v in nums), "non-integral hits")
                        values[family] = list(map(int, nums))
                    print(
                        i,
                        seed,
                        n,
                        round(row["effect"] * 768),
                        row["transmission_pairs"],
                        *present,
                        *(v for family in values for v in family),
                        file=f,
                    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scores", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--independent", action="store_true")
    export(**vars(p.parse_args()))
