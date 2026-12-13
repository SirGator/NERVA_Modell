"""Spike-only training and readout. Audit both against independent arithmetic."""

import numpy as np
from capability_lab.experiment import check
from capability_lab.choice import call


def learn(binary, requests, adaptive=True):
    jobs = [
        dict(op="fit", sources=n, adaptive=adaptive, lessons=lessons) for n, lessons in requests
    ]
    states = call(binary, "corroboration", jobs)
    for job, record in zip(jobs, states, strict=True):
        counts = np.zeros((job["sources"] * 2, 2), dtype=np.int64)
        for group, later in job["lessons"]:
            check(len(dict(group)) == len(set(map(tuple, group))), "conflict at one source")
            for origin, pulse in set(map(tuple, group)):
                counts[2 * origin + pulse, later] += 1
        check(
            record["steps"] == len(job["lessons"]) and record["arrivals"] == int(counts.sum()),
            "spike totals",
        )
        w = np.asarray(record["weights"])
        check(w.shape == counts.shape and np.all((0 <= w) & (w <= 1)), "invalid contacts")
        if adaptive:
            ref = ((counts + 1) / (counts.sum(1, keepdims=True) + 2)).astype(np.float32)
            expected = np.stack([counts[:, ::-1], counts], 1).reshape(-1, 2)
            check(
                np.array_equal(w, ref) and np.array_equal(record["pair_counts"], expected),
                "native updates differ from event count",
            )
    return states


def probe(binary, requests):
    jobs = [dict(op="probe", weights=weights, reports=reports) for weights, reports in requests]
    results = call(binary, "corroboration", jobs)
    for job, record in zip(jobs, results, strict=True):
        w = np.asarray(job["weights"], dtype=np.float32).astype(float)
        groups = [sorted({2 * ch + bit for ch, bit in r}) for r in job["reports"]]
        expected = np.array([w[group].sum(0) for group in groups])
        got = np.array(record["volts"])
        check(
            got.shape == expected.shape
            and np.max(np.abs(got - expected)) < 1e-4
            and sum(map(len, groups)) == record["arrivals"],
            "different native contributions",
        )
        record["max_error"] = float(np.max(np.abs(got - expected)))
        record["changes"] = int(
            ((got[:, 1] > got[:, 0]) != (expected[:, 1] > expected[:, 0])).sum()
        )
    return results


def contrast(weights):
    # A perfectly reversed sensor can be informative too. The sign of each
    # weight still determines the actual downstream neuron that it supports.
    return sorted(
        range(len(weights) // 2), key=lambda j: -abs(weights[2 * j + 1][1] - weights[2 * j][1])
    )


def advantage(volts):
    a, b = volts
    return b - a


def estimate(reports, default):
    return [
        int(advantage(pair) > 0) if abs(advantage(pair)) > 1e-5 else int(old)
        for pair, old in zip(reports, default, strict=True)
    ]
