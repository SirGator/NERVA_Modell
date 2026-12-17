"""Paired same-prefix size tests on the independently filmed movement families."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import json
from pathlib import Path
from random import Random
from subprocess import run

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


def prepare(bundle, allow_observed_prefix_mismatch=False):
    families = {name: [dict(r) for r in bundle["triples"] if r["family"] == name] for name in FAMILIES}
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
            exact = True
            for grid in ("stimuli", "coarse"):
                exact &= all(bundle[grid][short[k]] == bundle[grid][long[k]] for k in "ab")
                require(bundle[grid][short["c"]] != bundle[grid][long["c"]], "size manipulation retained C")
            if family == "heldout" and allow_observed_prefix_mismatch:
                short["prefix_exact"] = long["prefix_exact"] = exact
            else:
                require(exact, "size manipulation changed the precursor")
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
        comparison = {"scene": key[0], "kind": key[1], "prior_port": key[2], "direction": key[3],
                      "ports": [short["port2"], long["port2"]], "verdict": verdict,
                      "steps": [short["steps"], long["steps"]]}
        if "prefix_exact" in short:
            comparison["prefix_exact"] = short["prefix_exact"] and long["prefix_exact"]
        results.append(comparison)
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


def training_cases(dataset, source):
    training = []
    for seed in range(68131, 68134):
        order = list(source)
        Random(seed).shuffle(order)
        training.extend(spec(row, dataset) for row in order)
    return training


def acquire(binary, dataset, worlds):
    training = training_cases(dataset, worlds["source"])
    heldout = worlds["heldout"]
    probes = [spec(row, dataset) for row in heldout]
    treatments = ("intact", "frozen", "cut_receipt")
    variants = ("no_c", "prior", "anchor", "copy")

    def search(control):
        controls = [probe | ({"c": None} if kind == "no_c" else {"cut": kind})
                    for kind in variants for probe in probes] if control == "intact" else []
        return control, run_native(binary, "cohort", control, training, probes + controls)

    with ThreadPoolExecutor(max_workers=2) as workers:
        native = dict(workers.map(search, treatments))
    budgets = {tuple(record[k] for k in ("cells", "contacts", "regions")) for record in native.values()}
    require(len(budgets) == 1, "different anatomical budget")
    (cells, contacts, regions), = budgets
    apertures = anchors(heldout, dataset)
    reports = {}
    for arm, record in native.items():
        expected = len(heldout) * (1 + len(variants) if arm == "intact" else 1)
        require(len(record["probes"]) == expected and len(record["training"]) == len(training),
                "incomplete acquisition record")
        primary = record["probes"][:len(heldout)]
        reports[arm] = {}
        for field in ("early", "late", "persistence"):
            rows = []
            for label, probe in zip(heldout, primary, strict=True):
                fields = forecast.persist(probe["prefix"]) if field == "persistence" else probe[field]
                rows.append(label | {"result": read(fields, label, dataset, apertures[pair_key(label)])})
            reports[arm][field] = {"rows": rows, "pairs": pairs(rows)}
        require(all(s["time_us"] <= forecast.EARLY_US for probe in primary
                    for direction in ("fast", "slow") for s in probe["early"][direction]),
                "a forecast escaped its blind readout window")
    diagnostic = {}
    record = native["intact"]["probes"]
    baseline = record[:len(heldout)]
    for i, variant in enumerate(variants, 1):
        treated = record[i * len(heldout):(i + 1) * len(heldout)]
        if variant == "no_c":
            require(all(p["forecast"] == q["forecast"] and p["early"] == q["early"] and not q["outcome"]
                        for p, q in zip(baseline, treated, strict=True)), "third-frame intervention changed anticipation")
        else:
            require(all(p["outcome"] == q["outcome"] and p["late"] == q["late"]
                        for p, q in zip(baseline, treated, strict=True)), "probe cut changed physical feedback")
        diagnostic[variant] = {"tested": len(treated), "responded": sum(bool(t["forecast"]) for t in treated)}
    passed = True
    for scene in DEPTHS:
        gains = {arm: sum(p["scene"] == scene and p["verdict"] == "larger"
                          for p in reports[arm]["early"]["pairs"]) for arm in treatments}
        passed &= gains["intact"] >= 6 and all(gains["intact"] > gains[arm] for arm in treatments[1:])
    return {"inventory": {"cells": cells, "contacts": contacts, "regions": regions},
            "controls": reports, "diagnostic": diagnostic, "primarily_sufficient": passed,
            "native_sha256": runner.digest(native)}


def run_native(binary, architecture, control, training, probes, evidence=None, magnitude_relay=None):
    payload = {"architecture": architecture, "control": control, "training": training, "probes": probes}
    if evidence is not None:
        payload["evidence"] = evidence
    if magnitude_relay is not None:
        payload["magnitude_relay"] = magnitude_relay
    child = run([binary], input=json.dumps(payload), text=True, capture_output=True, timeout=900)
    require(child.returncode == 0, f"{architecture}/{control} Rust trial failed: {child.stderr}")
    return json.loads(child.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    binaries = parser.add_mutually_exclusive_group()
    binaries.add_argument("--relay-binary", type=Path)
    binaries.add_argument("--learn-binary", type=Path)
    parser.add_argument("--binary-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    require(len(args.sha256) == 64 and fingerprint(args.archive) == args.sha256, "different physical family")
    dataset = runner.load(args.archive)
    worlds = prepare(dataset)
    if args.relay_binary is None and args.learn_binary is None:
        print("verified", {family: len(rows) for family, rows in worlds.items()})
        return
    binary = (args.relay_binary or args.learn_binary).resolve()
    pinned = graded.BINARY if args.relay_binary else args.binary_sha256
    require(args.output and not args.output.exists() and fingerprint(binary) == pinned,
            "choose a fresh result path and verify the Rust binary")
    output = {"archive": args.sha256, "binary": pinned}
    if args.relay_binary:
        output["worlds"] = {family: {relay: late_probe(binary, dataset, triples, relay)
                                    for relay in graded.RELAYS} for family, triples in worlds.items()}
    else:
        output.update(acquire(binary, dataset, worlds))
    require(fingerprint(binary) == pinned and fingerprint(args.archive) == args.sha256, "replay source changed")
    if args.verify_against:
        require(runner.encode(output) == runner.encode(runner.load(args.verify_against)), "different graded replay")
    runner.save(args.output, output)
    if args.relay_binary:
        for family, results in output["worlds"].items():
            for relay, result in results.items():
                print(family, relay, Counter(p["verdict"] for p in result["pairs"]), flush=True)
    else:
        for arm, result in output["controls"].items():
            print(arm, {stage: Counter(p["verdict"] for p in record["pairs"])
                        for stage, record in result.items()}, flush=True)


if __name__ == "__main__":
    main()
