"""Probe a fixed native forecaster on independently captured physical depth swaps."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import forecast, prospective_choice, step_forecast
from ..step_confirmation import interior

CAPTURE_SHA = "682c84942d8fa45d425eaa6072fa4652376fec8d4e3a07dc56f20898f4bb3eeb"
RELAY_BINARY = "76c2475f40b7c248eec0db6a1dd4f4ec10d1040d7f5ede61678f7b97d9a5f791"
PORT = {"up": 3, "down": 1, "wait": None}
ARMS = ("intact", "frozen", "cut_receipt")


def match_pairs(bundle):
    groups = defaultdict(list)
    for label in bundle["triples"]:
        groups[label["mode"], label["family"], label["key"]].append(label)
    require(len(groups) == 9, "expected two translation families and one yaw family")
    for (mode, _, key), pair in groups.items():
        require({row["placement"] for row in pair} == {"near_left", "near_right"} and len(pair) == 2,
                "unpaired depth contrast")
        first, second = pair
        require(first["b"] == second["b"], "the depth swap changed view B")
        for grid in ("stimuli", "coarse"):
            pulses = bundle[grid]
            if mode == "translation":
                require(pulses[first["a"]] != pulses[second["a"]], "translation erased before the depth probe")
            else:
                require(all(pulses[first[k]] == pulses[second[k]] for k in "abc"),
                        "yaw changed the receptor evidence across the depth swap")
        if mode == "translation" and key != "wait":
            require(first["optics"]["near"] != second["optics"]["near"], "same near region in a depth swap")
    return groups


def measure(record, label, bundle):
    if label["key"] == "wait":
        return {"forecast_events": len(record["forecast"]),
                "field_spikes": sum(map(len, record["early"].values()))}
    aperture = bundle["panels"][label["b"]]
    read = step_forecast.read(record["early"], label, bundle, aperture)
    return read | {"sign_correct": read["signed_spikes"][0] > read["signed_spikes"][1]}


def summarize(results, pairs):
    movement = [r for r in results.values() if r["mode"] == "translation" and r["key"] != "wait"]
    summary = {}
    for condition in ("blind", "received", "cut_prior"):
        def joint(row):
            value = row[condition]
            return value["sign_correct"] and value["rank"] == "correct"

        values = [r[condition] for r in movement]
        summary[condition] = {"eligible": len(values), "sign": sum(r["sign_correct"] for r in values),
                              "joint": sum(joint(r) for r in movement),
                              "joint_pairs": sum(all(joint(results[key]) for key in pair) for pair in pairs)}
    summary["yaw_equal"] = all(
        a["native_early"] == b["native_early"] and a["native_forecast"] == b["native_forecast"]
        for (a, b) in pairs_for_mode(results, "yaw"))
    summary["wait_with_forecast"] = sum(r["blind"]["forecast_events"] > 0
                                        for r in results.values() if r["key"] == "wait")
    return summary


def pairs_for_mode(results, mode):
    groups = defaultdict(list)
    for row in results.values():
        if row["mode"] == mode:
            groups[row["family"], row["key"]].append(row)
    return groups.values()


def compare(binary, source, bundle, magnitude_relay=None):
    groups = match_pairs(bundle)
    labels = [r | {"port2": PORT[r["key"]]} for r in bundle["triples"]]
    trained = step_forecast.prepare(source)["source"]
    separation = interior.verify_input_separation(source, bundle, trained, labels)
    training = step_forecast.training_cases(source, trained)
    require(len(training) == 96, "changed acquisition curriculum")
    received = [step_forecast.spec(label, bundle) for label in labels]
    blind = [payload | {"c": None} for payload in received]
    cut = [payload | {"cut": "prior"} for payload in blind]
    size = len(labels)

    def row_key(label):
        return "/".join(label[k] for k in ("mode", "family", "placement", "key"))

    scored_pairs = [[row_key(row) for row in pair] for (mode, _, action), pair in groups.items()
                    if mode == "translation" and action != "wait"]

    def run(arm):
        response = step_forecast.run_native(binary, "cohort", arm, training, blind + received + cut,
                                            evidence="three_state", magnitude_relay=magnitude_relay)
        trials = response["probes"]
        require(len(trials) == 3 * size, "incomplete native transfer")
        rows = {}
        for label, a, b, prior_cut in zip(labels, trials[:size], trials[size:2 * size], trials[2 * size:],
                                          strict=True):
            require(a["early"] == b["early"] and a["forecast"] == b["forecast"] and not a["outcome"] and
                    not prior_cut["outcome"] and not any(a["late"].values()) and
                    (label["key"] == "wait" or bool(b["outcome"])) and
                    all(cell["time_us"] <= forecast.EARLY_US for field in a["early"].values() for cell in field),
                    "early response depended on C or missed the observation window")
            rows[row_key(label)] = label | {"blind": measure(a, label, bundle),
                                           "received": measure(b | {"early": b["late"]}, label, bundle),
                                           "cut_prior": measure(prior_cut, label, bundle),
                                           "native_early": a["early"], "native_forecast": a["forecast"]}
        return arm, {"inventory": {key: response[key] for key in ("cells", "contacts", "regions")},
                     "results": rows, "summary": summarize(rows, scored_pairs),
                     "native_sha256": runner.digest(response)}

    with ThreadPoolExecutor(max_workers=len(ARMS)) as executor:
        arms = dict(executor.map(run, ARMS))
    require(all(result["inventory"] == arms["intact"]["inventory"] for result in arms.values()),
            "transfer controls use different budgets")
    counts = arms["intact"]["summary"]["blind"]
    sign = counts["sign"] >= 7 and all(counts["sign"] > arms[name]["summary"]["blind"]["sign"]
                                       for name in ARMS[1:])
    rank = sign and counts["joint"] >= 6 and counts["joint_pairs"] >= 3
    report = {"arms": arms, "direction_gate": sign, "depth_gate": rank, "input_separation": separation,
              "source": prospective_choice.SOURCE_SHA, "capture": CAPTURE_SHA,
              "binary": RELAY_BINARY if magnitude_relay else interior.BINARY}
    if magnitude_relay:
        report["magnitude_relay"] = magnitude_relay
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "capture", "binary", "output"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--magnitude-relay", choices=("carry", "sham"))
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    binary_sha = RELAY_BINARY if args.magnitude_relay else interior.BINARY
    require(not args.output.exists() and fingerprint(args.source) == prospective_choice.SOURCE_SHA and
            fingerprint(args.capture) == CAPTURE_SHA and fingerprint(args.binary) == binary_sha,
            "changed native protocol or existing output")
    report = compare(args.binary.resolve(), runner.load(args.source), runner.load(args.capture), args.magnitude_relay)
    if args.verify_against:
        require(runner.encode(report) == runner.encode(runner.load(args.verify_against)), "native replay diverged")
    runner.save(args.output, report)
    print({name: row["summary"] for name, row in report["arms"].items()}, flush=True)


if __name__ == "__main__":
    main()
