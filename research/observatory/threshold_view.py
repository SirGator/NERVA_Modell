"""Generate a private, read-only view of verified E9b trajectories.

The schedule labels count padded examples. The grid indexes additional
processing cells. Only the largest wiring 91 was filmed live. Do not feed
these scores back to training or use them to select a checkpoint.
"""
import argparse
from collections import Counter
import os
from pathlib import Path

from echo import field_compare as check
from echo.mixed_score import GROUPS, INTERVALS, NAMES

from . import journal

CUES = tuple(c for group in ("single", "double", "mixed") for c in GROUPS[group])
SIZES = (0, 256, 1024, 4096, 16384)
SEEDS = (91, 92, 93)


def encode(test):
    """Compress only the new displays, checking the aggregate against their responses."""
    if len(set(CUES)) != 28:
        raise ValueError("unexpected E9b probes")
    values = [test["replies"][cue] for cue in CUES]
    if any(v not in ("a", "d", None) for v in values):
        raise ValueError("invalid physical response")
    hits = sum(v == ("a" if len(c.strip()) == 1 else "d") for v, c in zip(values, CUES, strict=True))
    if hits != test["new"]:
        raise ValueError("aggregate disagrees with displayed responses")
    return "".join(v or "-" for v in values)


def readout(data, n, seed):
    if (data["hidden"], data["wiring"]) != (n, seed):
        raise ValueError("wrong network")
    return {arm: {str(end): encode(data["branches"][arm]["tests"][str(end)])
                  for end in (0, *INTERVALS)} for arm in ("x5", "x12", "y5", "y12")}


def collect(root):
    if set(check.CONDITIONS) != {(n, w) for n in SIZES for w in (SEEDS if n else (0,))}:
        raise ValueError("incomplete or unexpected size grid")
    runs, totals = {}, Counter()
    for name in NAMES:
        ref = check.guest(root, name)
        variants = runs[name] = {}
        for n, seed in check.CONDITIONS:
            key = check.label(n, seed)
            data, counts = check.verify(ref, root/"scale"/name/key, n, seed)
            variants[key] = readout(data, n, seed)
            totals.update(counts)
    if totals["matched"] != 728:
        raise ValueError("E9b recordings were not reproduced")
    return dict(cues=CUES, sizes=SIZES, seeds=SEEDS, runs=runs, totals=totals)


def build(root, dest):
    data = collect(root)
    template = Path(__file__).with_suffix(".html").read_text()
    if template.count("/*DATA*/null") != 1:
        raise ValueError("missing data slot")
    page = template.replace("/*DATA*/null", journal.compact(data).replace("<", r"\u003c"))
    with dest.open("x") as stream:
        stream.write(page)
    return data["totals"]


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="private 09 archive")
    parser.add_argument("dest", type=Path, help="new local HTML file")
    print(build(**vars(parser.parse_args())))
