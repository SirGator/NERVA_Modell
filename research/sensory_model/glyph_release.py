"""Diagnostic shift of the motor threshold on the original two glyph alphabets."""

from itertools import islice

from .cohort import run
from .glyph_roles import (
    ALPHABETS,
    REVISION,
    SEEDS,
    STARTS,
    capture,
    check,
    eye,
    prepared,
)
from .glyph_roles import designs as calibrated
from .retinal_roles import summary


def designs():
    settings = calibrated()["paired"]
    lower = settings | {"config": settings["config"] | {"low": 0.220, "high": 0.365}}
    return {"lower": lower}


def groups(rows, names):
    feed = iter(prepared(rows))
    results = {}
    for group, first in zip(ALPHABETS, STARTS, strict=True):
        results[group] = summary(
            islice(feed, 35 * len(names)), range(first, first + 35), names, eye
        )
    if next(feed, None) is not None:
        raise ValueError("unexpected data after the study")
    return results


def report(rows):
    results = groups(rows, designs())
    return {"groups": results, "means": {k: x["means"]["lower"] for k, x in results.items()}}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
