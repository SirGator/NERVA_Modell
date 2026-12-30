"""Matched-order trajectories for the return of a visual rule or a motor association."""

from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import inspect, mask, readout, simulate
from sensory_organization.trials import digest

from .omission import outcomes
from .retention import job, swapped, verify_limits
from .reversal import practice

REVISION = "d093aafe20a84aadac6411f367949d95a95d4bed"
SEEDS = list(range(30730, 30734))
STEPS = tuple(range(0, 193, 24))
PANEL = (*range(72, 144), *range(192, 276), 288)
HISTORY = {
    "fresh": "",
    "unchanged": "SSSSSS",
    "rule": "SSNNNN",
    "opposite": "NNNNNN",
    "motor": "SSMMMM",
    "alternate": "MMMMMM",
}


def designs(histories=HISTORY):
    return {
        k: practice(history.rjust(6, "S") + "S" * 4) | {"history": history}
        for k, history in histories.items()
    }


def build(seed, w, spec):
    lesson = job(seed, w, spec)
    prior = len(spec["history"]) * 48
    # Drop unused prefix blocks entirely, preserving the identical
    # shuffled final exercises without introducing a fictitious clock.
    lesson["lessons"] = lesson["lessons"][288 - prior :]
    lesson["probes"] = [lesson["probes"][i] for i in PANEL]
    lesson["observe"] = ([96] if prior == 288 else []) + [prior + n for n in STEPS[:-1]]
    return lesson


def prefix(data, snapshot):
    k = snapshot["step"]
    return {name: data[name] for name in ("seed", "cells", "contacts", "timed_visual")} | {
        "weights": snapshot["weights"],
        "training": data["training"][:k],
        "tests": snapshot["tests"],
        "boundaries": [b for b in data["boundaries"] if b["step"] <= k],
    }


def check(seed, spec, records):
    inputs = []
    timeline = []
    for w, row in zip(range(2), records, strict=True):
        request = build(seed, w, spec)
        if digest(request) != row["request"]:
            raise ValueError("different rehearsal order")
        inputs.append((request["probes"], [(m["cue"], m["frames"]) for m in request["lessons"]]))
        data = row["response"]
        verify_limits(request, data)
        steps = {}
        for count, r in zip(request["observe"], data["trajectory"], strict=True):
            if count != r["step"]:
                raise ValueError("wrong number of previous lessons")
            then = prefix(data, r)
            previous = request | {"lessons": request["lessons"][:count]}
            verify_limits(previous, then)
            # Check every stimulus and synaptic change once below at the final count.
            steps[count] = inspect(previous | {"lessons": []}, then | {"training": []})
        steps[len(request["lessons"])] = inspect(request, data)
        timeline.append(steps)
    if inputs[0] != inputs[1]:
        raise ValueError("question meaning present in images")
    return timeline, dict(zip(PANEL, inputs[0][0], strict=True))


def capture(binary, seed, spec):
    data = [simulate(binary, build(seed, w, spec)) for w in range(2)]
    check(seed, spec, data)
    return data


def bits(values):
    return sum(int(passed) << j for j, passed in enumerate(values))


def measures(seed, worlds, probes, config=None):
    def keyed(rows):
        return [dict(zip(PANEL, x, strict=True)) for x in rows]

    values = keyed(worlds)
    config = config or {}
    old = outcomes(seed, values, probes, config)
    reverse = outcomes(seed, values[::-1], probes, config)
    shifted = outcomes(seed, keyed(swapped(worlds, seed)), probes, config)

    def transfer(invert):
        passed = []
        for i in range(240, 276, 4):
            passed.append(
                all(
                    readout(values[w][k], config)
                    == mask(probes[k]["frames"][w ^ (k % 2) ^ invert]["cue"])
                    for w in range(2)
                    for k in range(i, i + 4)
                )
            )
        return bits(passed)

    return {
        "correct": bits(old["full"]),
        "internal": bits(old["exact"]),
        "opposite": bits(reverse["full"]),
        "alternate": bits(shifted["full"]),
        "transfer": transfer(0),
        "reverse_transfer": transfer(1),
    }


def assess(row):
    d = row["description"]
    t, probes = check(d["seed"], d["spec"], row["records"])
    base = 48 * len(d["spec"]["history"])
    scores = {str(k - base): measures(d["seed"], [r[k] for r in t], probes) for k in t[0]}
    return scores


def stable(counts, goal=15):
    # The first of two consecutive passing measurements. A missing
    # crossing is right-censored and never imputed as an observed time.
    for i in range(len(counts) - 1):
        if min(counts[i : i + 2]) >= goal:
            return STEPS[i]
    return None


def summary(steps):
    curves = {k: [steps[str(j)][k].bit_count() for j in STEPS] for k in steps["0"]}
    perf = curves["correct"]
    return {
        "stable": stable(perf),
        "area": (sum(perf) - 0.5 * (perf[0] + perf[-1])) / 144,
        "curves": curves,
    }


def describe(rows):
    results = {}
    signatures = {}
    for row in rows:
        meta = row["description"]
        n = str(meta["seed"])
        for w in range(2):
            end = build(int(n), w, meta["spec"])["lessons"][-192:]
            key = digest(end)
            if signatures.setdefault((n, w), key) != key:
                raise ValueError("relearning episodes must agree exactly with initial learning")
        measured = assess(row)
        results.setdefault(n, {})[meta["name"]] = {"masks": measured} | summary(measured)
    means = {}
    for k in next(iter(results.values())):
        records = [item[k] for item in results.values()]
        means[k] = {
            "area": mean(x["area"] for x in records),
            "stable": [
                sum(x["stable"] is not None and x["stable"] <= t for x in records) for t in STEPS
            ],
            "curves": {
                f: [mean(x["curves"][f][j] for x in records) for j in range(len(STEPS))]
                for f in records[0]["curves"]
            },
        }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
