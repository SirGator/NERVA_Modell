"""Reconstruct all native contact traces from the private optical replay receipts."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from baby0.vm import require
from neural_scaling import runner

from ..recency_locality import audit
from ..recency_replay import credit_audit as base
from . import study


def examine(session, table, geometry):
    fields, shared, _ = geometry
    shared = np.array(sorted(shared), dtype=np.intp)
    arm = session["arm"]
    learning = arm != "frozen"
    weights = np.zeros((4, audit.N_FEATURES), dtype=np.float32)
    frequency = np.zeros(audit.N_FEATURES, dtype=np.float32)
    counts = Counter()
    seen = set()
    largest_error = 0.
    for row in session["rows"]:
        pose = tuple(row["pose"])
        field = fields[pose]
        proposal = row["proposal"]["recency"]
        require(proposal["features"] == len(field), "changed local feature count")
        predicted = audit.masses(weights, field)
        measured = np.array(proposal["inhibition"], dtype=np.float32)
        error = float(np.max(np.abs(predicted - measured)))
        require(error <= audit.ATOL, "delivered inhibition diverged")
        largest_error = max(largest_error, error)
        common = audit.masses(weights, shared)
        for port, key in enumerate(study.common.KEYS):
            exit_ = table.edges[pose, key]
            if exit_[2] != pose and exit_[4] and (pose, key) not in seen:
                counts["untried_cases"] += 1
                counts["delivered_mass"] += float(predicted[port])
                counts["common_mass"] += float(common[port])

        before = weights.copy()
        confirmed = base.confirm(row)
        if learning:
            weights *= base.DECAY
            if confirmed is not None:
                if arm == "habituating":
                    multiplier = np.float32(1.) - frequency[field]
                else:
                    multiplier = np.float32(0.25 if arm == "attenuated" else 1.)
                weights[confirmed, field] = np.minimum(
                    weights[confirmed, field] + base.STEP * multiplier, base.BOUND)
                counts["confirmed"] += 1
            if arm == "habituating":
                sample = np.zeros_like(frequency)
                sample[field] = 1.
                frequency += np.float32(0.125) * (sample - frequency)
        report = row["receipt"]["recency"]
        total = np.cumsum(weights, axis=1, dtype=np.float32)[:, -1]
        require(np.allclose(report["weight"], total, atol=audit.ATOL, rtol=0.) and
                np.count_nonzero(weights != before, axis=1).tolist() == report["changes"],
                "recorded local credit diverged")
        if confirmed is not None and tuple(row["target"]) != pose:
            seen.add((pose, study.common.KEYS[confirmed]))
        counts["receipts"] += 1
    return counts, largest_error


def summarize(folder):
    tables, _ = study.inputs()
    fields = {scene: audit.geometry(table) for scene, table in tables.items()}
    results = defaultdict(Counter)
    largest_error = 0.
    for scene, seed, arm in study.CASES:
        if arm == "random":
            continue
        data = runner.load(folder / f"{scene}-{seed}-{arm}.json.gz")
        require((data["scene"], data["seed"], data["arm"]) == (scene, seed, arm), "changed trial ID")
        counts, error = examine(data, tables[scene], fields[scene])
        largest_error = max(largest_error, error)
        results[scene, arm].update(counts)
    return {"audited": sum(r["receipts"] for r in results.values()), "max_delivered_error": largest_error,
            "untried_candidates": {f"{scene}/{arm}": dict(r) | {
                "shared_mass_fraction": r["common_mass"] / r["delivered_mass"] if r["delivered_mass"] else None
            } for (scene, arm), r in results.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = summarize(args.private)
    if args.output.exists():
        require(runner.encode(runner.load(args.output)) == runner.encode(report), "different credit audit")
    else:
        runner.save(args.output, report)
    print(report)


if __name__ == "__main__":
    main()
