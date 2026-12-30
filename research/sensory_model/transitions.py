"""Identify the same acquired, lost and recovered pairs across the predeclared conditions."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import read


def history(masks, field, start, later, intervention=None):
    counts = Counter()
    for trial in masks.values():
        a, b = [trial[k][field] for k in (start, later)]
        if (a | b) >> 18 or a < 0 or b < 0:
            raise ValueError("invalid case mask")
        lost = a & ~b
        counts.update(
            acquired=a.bit_count(),
            lost=lost.bit_count(),
            kept=(a & b).bit_count(),
            new=(b & ~a).bit_count(),
        )
        if intervention:
            c = trial[intervention][field]
            if not 0 <= c < 1 << 18:
                raise ValueError("invalid treated mask")
            counts.update(
                recovered=(c & lost).bit_count(),
                still_correct=(c & a & b).bit_count(),
                outside=(c & ~a).bit_count(),
            )
    return dict(counts)


def show(archive):
    masks = read(archive)["masks"]
    for field in ("full", "exact"):
        for initial, late, copy in (
            ("trained", "SSS", "SSS-only-prediction"),
            ("trained", "SSS", "SSS-only-gate"),
            ("trained", "SSS", "SSS-only-motor"),
            ("trained", "SSS", "SSS-late"),
            ("trained", "SSSS", "SSSS-late"),
            ("trained", "SSSSSS", "SSSSSS-late"),
        ):
            print(field, late, copy, history(masks, field, initial, late, copy))
        for end in ("SSSS-each", "SSSSSS-each", "SSM-each", "SSN-each"):
            print(field, end, history(masks, field, "SS-each", end))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("estimates", type=Path)
    show(p.parse_args().estimates)
