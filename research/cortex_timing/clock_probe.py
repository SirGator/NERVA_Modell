"""Exploratory readout-clock sensitivity on the measured F spike traces."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check
from neural_scaling import runner
from representation_capacity.analysis import accuracy
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
ROOT = HERE / "results/confirm"
OFFSETS = (0, 62, 125, 187)


def raster(spikes, offset):
    return Counter(((stamp + offset) // 250, cell) for stamp, cell in spikes)


def evaluate(records):
    for arm, offset, paired in product(
        ("baseline", "delay_lane"), OFFSETS, (True, False)
    ):
        correct, clear, n = 0, 0, 0
        for sample in records:
            row = next(
                a
                for a in sample["result"]["arms"]
                if a["weights"] == "initial" and a["regime"] == arm
            )
            a = [
                raster(s["spikes"], offset if paired else 0) for s in row["references"]
            ]
            b = [raster(s["spikes"], offset) for s in row["probes"]]
            c, d = accuracy(a, b)
            correct += c
            clear += d
            n += len(b)
        yield {
            "regime": arm,
            "offset_us": offset,
            "matched_bin_offsets": paired,
            "correct": correct,
            "clear": clear,
            "n": n,
        }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect", action="store_true")
    args = p.parse_args()
    metrics = list(evaluate(runner.load(ROOT / "observations.json.gz")["records"]))
    expected = ROOT / "readout_clock.csv"
    if args.collect:
        check(not expected.exists(), "preserve archived clock analysis")
        write(expected, metrics)
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / expected.name
        write(output, metrics)
        check(output.read_bytes() == expected.read_bytes(), "clock table changed")
    print("Verified", len(metrics), "readout-clock conditions")


if __name__ == "__main__":
    main()
