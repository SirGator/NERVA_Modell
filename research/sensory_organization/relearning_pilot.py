"""Open calibration of repeated, unseen and unrelated sensory practice."""

import json
from argparse import ArgumentParser
from pathlib import Path

from .relearning import REVISION, aligned, capture, check_family, specifications
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29800, 29808))


def series(seeds, plans, score):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    p.add_argument("--estimates", required=True, type=Path)
    a = p.parse_args()
    if bool(a.binary) != bool(a.folder):
        p.error("specify both folder and binary")
    if a.binary:
        cost = collect(a.binary, a.folder, seeds, plans, a.jobs, revision=REVISION, runner=capture)
        print(json.dumps(cost), flush=True)
        write(a.archive, assemble(a.folder, seeds, plans, revision=REVISION, checker=check_family))
    rows = read(a.archive)
    verify(rows, seeds, plans, revision=REVISION, checker=check_family)
    samples = {}
    for i, seed in enumerate(seeds):
        block = rows[i * len(plans) : (i + 1) * len(plans)]
        data = {(s, h, k): r for s, h, k, r in aligned(block)}
        samples[str(seed)] = score(seed, data)
    write(a.estimates, samples)
    print("verified", len(rows), "families")


if __name__ == "__main__":
    from .savings import cases

    series(SEEDS, specifications(), cases)
