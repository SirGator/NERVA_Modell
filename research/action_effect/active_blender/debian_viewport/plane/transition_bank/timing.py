"""Post-hoc localization of the failed exact-timing criterion. Retain every pulse."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export, verify


def clock(sequence):
    stamps = defaultdict(list)
    for t, address in sequence:
        stamps[address].append(t)
    return {(address, rank): t for address, values in stamps.items() for rank, t in enumerate(sorted(values), 1)}


def differences(left, right, identifiers):
    a, b = clock(left), clock(right)
    require(a.keys() == b.keys(), "different multiplicity on at least one signed address")
    return [identifiers | {"address": address, "rank": rank, "first_us": a[address, rank],
                           "other_us": b[address, rank], "delta_us": b[address, rank] - a[address, rank]}
            for address, rank in sorted(a) if a[address, rank] != b[address, rank]]


def evaluate(bundle):
    effects = verify.check_inputs(bundle)
    images, edges = defaultdict(dict), defaultdict(list)
    for session in bundle["sessions"]:
        export.audit(session)
        for row in export.history(session):
            for side in ("before", "after"):
                pose = tuple(row[side + "_pose"])
                images[pose].setdefault(row[side], (session["order"], row["step"], side))
            key = tuple(row["before_pose"]), row["key"]
            edges[key].append((row["step"], effects[row["before"], row["after"]]))
    result = []
    for (x, y), observations in sorted(images.items()):
        for field in verify.FIELDS:
            seen = set()
            first = next(iter(observations))
            for digest, location in observations.items():
                values = bundle[field][digest]
                code = tuple(map(tuple, values))
                if code in seen:
                    continue
                seen.add(code)
                result.extend(differences(bundle[field][first], values, {
                    "field": field, "x": x, "y": y, "key": "", "first_image": first, "other_image": digest,
                    "first_source": "/".join(map(str, observations[first])),
                    "other_source": "/".join(map(str, location))}))
    for ((x, y), key), ((i, a), (j, b)) in sorted(edges.items()):
        for field in ("old", "pulse"):
            result.extend(differences(a[field], b[field], {
                "field": field, "x": x, "y": y, "key": key, "first_source": f"forward/{i}",
                "other_source": f"reverse/{j}"}))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    rows = evaluate(runner.load(c.ARCHIVE))
    result = c.RESULTS / "timing.csv"
    if args.command == "write":
        require(not result.exists(), "preserve clock comparisons")
        write(result, rows)
    with TemporaryDirectory() as work:
        path = Path(work) / result.name
        write(path, rows)
        require(path.read_bytes() == result.read_bytes(), "changed local pulse latencies")
    print("different timestamps", len(rows), "max absolute shift (us)", max(abs(r["delta_us"]) for r in rows))
