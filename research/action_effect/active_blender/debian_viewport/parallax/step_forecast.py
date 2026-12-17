"""Paired same-prefix size tests on the independently filmed movement families."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import forecast, graded, readout

PORTS = {0: 2, 1: -3, 2: -2, 3: 3}
FAMILIES = ("source", "heldout")
DEPTHS = ("near_left", "near_right")


def pair_key(row):
    signed_step = PORTS[row["port2"]]
    return row["scene"], row["kind"], row["port1"], 1 if signed_step > 0 else -1


def prepare(bundle):
    families = {name: [r for r in bundle["triples"] if r["family"] == name] for name in FAMILIES}
    require(len(bundle["triples"]) == sum(map(len, families.values())), "unexpected capture family")
    codes = {}
    triples = bundle["stimuli"]
    for family, rows in families.items():
        require(len(rows) == 32 and {r["scene"] for r in rows} == set(DEPTHS),
                "incomplete depth, action, and direction matrix")
        cells = defaultdict(list)
        for row in rows:
            cells[pair_key(row)].append(row)
        require(len(cells) == 16, "pair partition misses a first-move, direction or depth condition")
        for pair in cells.values():
            require(len(pair) == 2, "unmatched next action codes")
            short, long = sorted(pair, key=lambda row: abs(PORTS[row["port2"]]))
            require([abs(PORTS[row["port2"]]) for row in (short, long)] == [2, 3], "different action sizes")
            for grid in ("stimuli", "coarse"):
                require(all(bundle[grid][short[k]] == bundle[grid][long[k]] for k in "ab") and
                        bundle[grid][short["c"]] != bundle[grid][long["c"]],
                        "size manipulation changed the precursor or retained C")
        codes[family] = forecast.picture_sets(triples[r[k]] for r in rows for k in "abc")
    require(not any(a & b for a, b in zip(codes["source"], codes["heldout"], strict=True)),
            "acquisition and held-out images overlap")
    return families


def spec(triple, bundle):
    return {k: bundle["stimuli"][triple[k]] for k in "abc"} | {"motor": triple["port2"]}


def anchors(rows, dataset):
    return {pair_key(row): dataset["panels"][row["b"]] for row in rows if abs(PORTS[row["port2"]]) == 2}


def read(fields, triple, bundle, aperture):
    direction = 1 if PORTS[triple["port2"]] < 0 else -1
    b, c = (bundle["panels"][triple[k]] for k in "bc")
    physical = {name: c[name]["x"] - b[name]["x"] for name in readout.PANELS}
    require(all(dx * direction > 0 for dx in physical.values()), "invalid physical image displacement")
    faster = max(physical, key=lambda name: abs(physical[name]))
    counts = readout.native_fields(fields, aperture, aperture, direction)
    signed = Counter(s["direction"] for key in ("fast", "slow") for s in fields[key])
    valid = signed[direction] > signed[-direction] and all(sum(v) for v in counts.values())
    fast_fraction = sum((Fraction(v[1], sum(v)) for v in counts.values()), Fraction()) if valid else None
    return {"fast_fraction_sum": [fast_fraction.numerator, fast_fraction.denominator]
            if fast_fraction is not None else None,
            "signed_spikes": [signed[direction], signed[-direction]], "physical_displacement_px": physical,
            "rank": readout.order(counts, faster), "counts": counts}


def pairs(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[pair_key(row)].append(row)
    results = []
    for key, group in groups.items():
        short, long = sorted(group, key=lambda row: abs(PORTS[row["port2"]]))
        a, b = short["result"]["fast_fraction_sum"], long["result"]["fast_fraction_sum"]
        if a is None or b is None:
            verdict = "silent_or_wrong_direction"
        else:
            small, large = Fraction(*a), Fraction(*b)
            verdict = "larger" if large > small else "tie" if large == small else "reversed"
        results.append({"scene": key[0], "kind": key[1], "prior_port": key[2], "direction": key[3],
                        "ports": [short["port2"], long["port2"]], "verdict": verdict,
                        "steps": [short["steps"], long["steps"]]})
    return results


def late_probe(binary, dataset, family, relay):
    cases = [({"scene": triple["scene"]}, {"before": triple["b"], "after": triple["c"]})
             for triple in family]
    result = readout.measure(binary, cases, dataset, None if relay == "legacy" else relay)
    baseline = result["intact"]
    apertures = anchors(family, dataset)
    rows = [triple | {"result": read(trace, triple, dataset, apertures[pair_key(triple)])}
            for triple, trace in zip(family, baseline["trials"], strict=True)]
    return {"native_sha256": runner.digest(result), "rows": rows, "pairs": pairs(rows),
            "cells": baseline["cells"], "contacts": baseline["contacts"], "regions": baseline["regions"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--relay-binary", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    require(len(args.sha256) == 64 and fingerprint(args.archive) == args.sha256, "different physical family")
    dataset = runner.load(args.archive)
    worlds = prepare(dataset)
    if args.relay_binary is None:
        print("verified", {family: len(rows) for family, rows in worlds.items()})
        return
    binary = args.relay_binary.resolve()
    require(args.output and not args.output.exists() and fingerprint(binary) == graded.BINARY,
            "choose a fresh result path and the pinned relay")
    output = {"archive": args.sha256, "binary": graded.BINARY,
              "worlds": {family: {relay: late_probe(binary, dataset, triples, relay)
                                  for relay in graded.RELAYS} for family, triples in worlds.items()}}
    if args.verify_against:
        require(runner.encode(output) == runner.encode(runner.load(args.verify_against)), "different graded replay")
    runner.save(args.output, output)
    for family, results in output["worlds"].items():
        for relay, result in results.items():
            print(family, relay, Counter(p["verdict"] for p in result["pairs"]), flush=True)


if __name__ == "__main__":
    main()
