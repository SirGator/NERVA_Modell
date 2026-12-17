"""Exact carrier ranks and no-history collisions in archived Blender evidence."""

import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import study


def carrier_rank(rows):
    # The binary carrier vectors and their Gram matrix have the same real rank.
    columns = [[Fraction(len(left & right)) for right in rows] for left in rows]
    rank = 0
    for i in range(len(columns)):
        pivot = next((row for row in range(rank, len(columns)) if columns[row][i]), None)
        if pivot is None:
            continue
        columns[rank], columns[pivot] = columns[pivot], columns[rank]
        basis = columns[rank]
        for row in columns[rank + 1:]:
            strength = row[i] / basis[i]
            if strength:
                row[:] = [item - strength * other for item, other in zip(row, basis, strict=True)]
        rank += 1
    return rank


def source_rank(table):
    ranks = {}
    for condition in study.CONDITIONS:
        matrices = {
            "tonic": [study.addresses(table[scene, condition, pose, "wait"]["tonic"])
                      for scene, pose in product(study.SCENES, study.POSES)],
            "effect": [study.addresses(table[scene, condition, pose, key]["effect"])
                       for scene, pose, key in product(study.SCENES, study.POSES, study.KEYS)],
        }
        ranks[condition] = {name: {"rank": carrier_rank(rows), "rows": len(rows),
                                  "distinct": len({frozenset(row) for row in rows})}
                            for name, rows in matrices.items()}
    return ranks


def report_native(table, bundle):
    report = {}
    for history in bundle["histories"]:
        key = history["condition"], history["arm"]
        value = report.setdefault(key, {"identical_input_comparisons": 0, "identical_native_trace": 0,
                                         "distinct_sensor_targets": 0})
        lookup = {(row["scene"], row["pose"], row["key"]): index
                  for index, row in enumerate(history["endpoints"])}
        for pose, motor in product(study.POSES, study.KEYS):
            origin, counterfactual = ((scene, pose, motor) for scene in study.SCENES)
            original = table[(origin[0], history["condition"], pose, motor)]
            swap = table[(counterfactual[0], history["condition"], pose, motor)]
            if original["tonic"] != swap["tonic"]:
                continue
            value["identical_input_comparisons"] += 1
            trace = history["native"]["after"]
            value["identical_native_trace"] += trace[lookup[origin]] == trace[lookup[counterfactual]]
            value["distinct_sensor_targets"] += study.addresses(original["effect"]) != study.addresses(swap["effect"])
        require(value["identical_native_trace"] == value["identical_input_comparisons"],
                "identical RGB and motor from the same cloned state diverged")
    return {" / ".join(key): value for key, value in report.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default=study.CAPTURE, type=Path)
    parser.add_argument("--archive", type=Path)
    options = parser.parse_args()
    table = study.load_capture(options.capture)
    report = {"carrier_ranks": source_rank(table), "source_comparison": study.input_audit(table)}
    if options.archive:
        bundle = runner.load(options.archive)
        require(bundle["build"]["capture"] == checksum(options.capture), "incorrect physical reference")
        report["native_collisions"] = report_native(table, bundle)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
