"""Exploratory pair geometry of the twelve verified, private terminal images."""

import argparse
import gzip
import json
from hashlib import sha256
from itertools import combinations
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ndm_choice.analysis import check
from neural_scaling import runner
from selectivity.tables import write

from .desktop import sessions
from .study import HERE

SCALES = ((16, 16), (32, 32), (160, 100), (1280, 800))


def acquire(private, bundle):
    frames = {}
    for name in bundle:
        folder = private / "replication" / name
        slot = runner.load(folder / "current.json")["slot"]
        raw = gzip.decompress((folder / slot / "screen.rgb.gz").read_bytes())
        check(
            sha256(raw).hexdigest() == json.loads(bundle[name]["lines"][-1])["after"],
            "final frame differs",
        )
        frames[name] = np.frombuffer(raw, dtype=np.uint8).reshape((800, 1280, 3))
    records = []
    for w, h in SCALES:
        # All cells have equal area, so integer sums give the same cosine as means.
        x = {
            k: a.reshape(h, 800 // h, w, 1280 // w, 3)
            .sum(axis=(1, 3), dtype=np.int64)
            .ravel()
            for k, a in frames.items()
        }
        for p, q in combinations(sorted(x), 2):
            a, b = x[p], x[q]
            records.append([w, h, p, q, int(a @ a), int(b @ b), int(a @ b)])
    return {
        "frames": {k: sha256(v).hexdigest() for k, v in frames.items()},
        "products": records,
    }


def verify(data, bundle):
    names = sorted(x[0] for x in sessions())
    check(
        data["frames"]
        == {k: json.loads(bundle[k]["lines"][-1])["after"] for k in names},
        "journal mismatch",
    )
    rows = data["products"]
    check(
        [tuple(r[:4]) for r in rows]
        == [(w, h, p, q) for w, h in SCALES for p, q in combinations(names, 2)],
        "pairs",
    )
    table = []
    for w, h in SCALES:
        pairs = []
        norms = {}
        close = 0
        for width, _, p, q, u, v, d in rows:
            if width != w:
                continue
            check(
                u > 0
                and v > 0
                and 0 <= d
                and d * d <= u * v
                and norms.setdefault(p, u) == u
                and norms.setdefault(q, v) == v,
                "invalid Gram entry",
            )
            pairs.append(d / sqrt(u * v))
            close += int(400 * d * d >= 289 * u * v)
        table.append(
            {
                "w": w,
                "h": h,
                "pairs": len(pairs),
                "above_or_equal_0.85": close,
                "min": min(pairs),
                "max": max(pairs),
            }
        )
    return table


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private", type=Path)
    p.add_argument("--generate", action="store_true")
    args = p.parse_args()
    root = HERE / "results"
    bundle = runner.load(root / "desktop.json.gz")
    file = root / "geometry.json.gz"
    csv = root / "geometry.csv"
    if args.private:
        observed = acquire(args.private, bundle)
        if args.generate:
            check(not file.exists() and not csv.exists(), "already generated")
            runner.save(file, observed)
            write(csv, verify(observed, bundle))
        check(runner.load(file) == observed, "private reconstruction")
    rows = verify(runner.load(file), bundle)
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / csv.name
        write(target, rows)
        check(target.read_bytes() == csv.read_bytes(), "summary mismatch")
    print(rows)
