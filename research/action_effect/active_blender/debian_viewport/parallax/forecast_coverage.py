"""Audit the observed per-address acquisition support of the blind experiment."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner

from . import forecast
from . import readout


def addresses(motions):
    return {(r["x"], r["y"], r["channel"], r["dx"]) for r in motions}


def candidates(motions):
    addresses_by_endpoint = defaultdict(set)
    for x, y, channel, dx in addresses(motions):
        addresses_by_endpoint[x + dx, y, channel].add(dx)
    return addresses_by_endpoint


def diagnose(raw, episodes, labels):
    intact = raw["intact"]
    learned = Counter()
    for experience, receipt in zip(episodes, intact["training"], strict=True):
        previous = candidates(receipt["prefix"])
        for *endpoint, next_dx in addresses(receipt["outcome"]):
            site = tuple(endpoint)
            for dx in previous[site]:
                learned[site, dx, next_dx, experience["motor"]] += 1
    counts = defaultdict(Counter)
    for case, response in zip(labels, intact["probes"], strict=True):
        arm = case["arm"]
        if arm not in ("primary", "reversal"):
            continue
        previous = candidates(response["prefix"])
        port = forecast.PORT[case["key"]]
        true, predicted = map(addresses, (response["outcome"], response["forecast"]))
        row = counts[arm]
        row["trials"] += 1
        row["true_events"] += len(true)
        row["predicted_events"] += len(predicted)
        row["matched_events"] += len(true & predicted)
        for *endpoint, next_dx in true:
            site = tuple(endpoint)
            row["true_with_previous_endpoint"] += site in previous
            row["true_with_confirmed_candidate"] += any(
                learned[site, dx, next_dx, port] for dx in previous.get(site, ()))
        for *endpoint, next_dx in predicted:
            site = tuple(endpoint)
            require(any(learned[site, dx, next_dx, port] for dx in previous.get(site, ())),
                    "early spike has no observed training correspondence at its local address")
    return {"total_confirmed_contact_types": len(learned), "coverage": dict(counts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = runner.load(args.raw)
    result = runner.load(args.summary)
    require(runner.digest(raw) == result["native_sha256"], "raw replies do not match the blind run")
    training, _, labels = forecast.prepare(runner.load(readout.ARCHIVE), runner.load(forecast.HOLDOUT))
    report = diagnose(raw, training, labels)
    require(not args.output.exists(), "preserve previous measurement")
    runner.save(args.output, report)
    print(report)


if __name__ == "__main__":
    main()
