"""Separate learned visual co-response from convergent timing and firing rates."""

import json
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import mean

from .development import acquire, summarize_starts, variant
from .estimates import estimate
from .recruitment import ordered
from .trials import read, write

SEEDS = list(range(29600, 29632))
CONDITIONS = (
    "static",
    "random",
    "synchronous",
    "shuffled",
    "randommore",
    "synchronousmore",
    "shuffledmore",
)
TIMES = ("interleaved", "inverted")


def designs():
    return ordered(
        {
            t + "-" + k: variant(t, k.removesuffix("more"), k.endswith("more"))
            for t, k in product(TIMES, CONDITIONS)
        }
    )


def report(samples):
    if set(samples) != set(map(str, SEEDS)):
        raise ValueError("unexpected growth cohort")
    metrics = list(next(iter(samples["29600"].values())))
    values = {
        k: {
            m: [mean(samples[str(seed)][t + "-" + k][m] for t in TIMES) for seed in SEEDS]
            for m in metrics
        }
        for k in CONDITIONS
    }

    def diff(a, b):
        return {
            k: estimate(
                [x - y for x, y in zip(values[a][k], values[b][k], strict=True)],
                0.975
                if a == "synchronousmore" and b == "shuffledmore" and k in ("specific", "kept")
                else 0.95,
            )
            for k in metrics
        }

    diffs = {
        k: diff(a, b)
        for k, (a, b) in {
            "intact": ("synchronousmore", "shuffledmore"),
            "random": ("synchronousmore", "randommore"),
            "frequency": ("shuffledmore", "randommore"),
            "pause": ("synchronousmore", "synchronous"),
            "early": ("synchronous", "shuffled"),
            "total": ("synchronousmore", "static"),
        }.items()
    }
    return {
        "primary": {k: diffs["intact"][k] for k in ("specific", "kept")},
        "contrasts": diffs,
        "means": {key: {k: mean(v) for k, v in x.items()} for key, x in values.items()},
        "starts": samples,
    }


def run(args):
    variants = designs()
    records = []
    engine = set()
    samples = {}
    for i in range(0, len(SEEDS), 8):
        batch = SEEDS[i : i + 8]
        path = args.archive.with_name(f"growth-{batch[0]}-{batch[-1]}.json.gz")
        if args.binary:
            write(path, acquire(args, batch, variants))
        records.append({"file": path.name, "sha256": sha256(path.read_bytes()).hexdigest()})
        data = read(path)
        engine.update(row["description"]["engine"] for start in data for row in start["trials"])
        samples.update(summarize_starts(data, batch, variants, specificity=True))
        del data
    if len(engine) != 1:
        raise ValueError("mismatched engines")
    index = {"files": records, "engine": engine.pop()}
    if args.binary:
        write(args.archive, index)
    if read(args.archive) != index:
        raise ValueError("unexpected archive")
    output = report(samples)
    write(args.estimates, output)
    print(json.dumps(output["primary"]))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", type=int, default=5)
    p.add_argument("--estimates", required=True, type=Path)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("specify both folder and binary")
    run(args)
