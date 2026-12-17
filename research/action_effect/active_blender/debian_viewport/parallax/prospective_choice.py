"""Extract exact matched physical endpoint cases for a native motor-choice study."""

import argparse
from collections import Counter
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import forecast

SOURCE_SHA = "b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f"
CONFIRMATION_SHA = "5549113bf2539f918c796fb0cea913ed67050532c7eacdf37e061b253016f9f0"
PORT = {"up": 0, "down": 1}
ENDPOINTS = ((47, 49, 50), (56, 58, 59))


def fixtures(bundle, family):
    result = []
    signals = {tuple(p["pair"]): p["pulse"] for p in bundle["phasic"]}
    for session in bundle["sessions"]:
        if session["family"] != family:
            continue
        rows = {r["step"]: r for r in session["rows"]}
        for incoming, blocked, effective in ENDPOINTS:
            arrival, still, move = (rows[i] for i in (incoming, blocked, effective))
            pose = arrival["after_pose"]
            require(abs(pose) == 6 and arrival["before_pose"] != pose and
                    still["before_pose"] == still["after_pose"] == pose == move["before_pose"] and
                    move["after_pose"] != pose, "expected real inward movement at a fixed camera boundary")
            require({still["key"], move["key"]} == set(PORT), "inconsistent matched actions")
            require(not signals[still["before"], still["after"]] and signals[move["before"], move["after"]],
                    "camera marker motion or blocked optical control failed")
            matched = (arrival["after"], still["before"], still["after"], move["before"])
            for grid in ("stimuli", "coarse"):
                codes = bundle[grid]
                require(all(codes[frame] == codes[matched[0]] for frame in matched) and
                        codes[move["after"]] != codes[matched[0]], "endpoints not matched in receptor representation")
            result.append({"family": family, "scene": session["scene"], "endpoint": pose,
                           "steps": [incoming, blocked, effective], "rgb_matched": len(set(matched)) == 1,
                           "a": arrival["before"], "b": arrival["after"],
                           "c": {PORT[row["key"]]: row["after"] for row in (still, move)},
                           "effective_port": PORT[move["key"]]})
    require(len(result) == 4, "four fixed appearance and endpoint combinations required")
    return result


def prepare(source, confirmation):
    acquired, new = fixtures(source, "source"), fixtures(confirmation, "confirmation")
    a = forecast.picture_sets(source["stimuli"][key] for row in acquired for key in (row["a"], row["b"], *row["c"].values()))
    b = forecast.picture_sets(confirmation["stimuli"][key] for row in new for key in (row["a"], row["b"], *row["c"].values()))
    require(not any(left & right for left, right in zip(a, b, strict=True)), "confirmation repeats source input")
    training = []
    for seed in range(11041, 11044):
        order = [(row, port) for row in acquired for port in PORT.values()]
        Random(seed).shuffle(order)
        training.extend(order)
    full = {}
    data = source["stimuli"]
    for mode in ("learned", "swapped"):
        full[mode] = [{"a": data[row["a"]], "b": data[row["b"]], "c": data[row["c"][port]],
                       "motor": port if mode == "learned" else 1 - port} for row, port in training]
    probes = [{"a": confirmation["stimuli"][row["a"]], "b": confirmation["stimuli"][row["b"]]}
              for row in new]
    return full, probes, acquired, new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--confirmation", type=Path, required=True)
    parser.add_argument("--private-output", type=Path)
    args = parser.parse_args()
    require(fingerprint(args.source) == SOURCE_SHA and fingerprint(args.confirmation) == CONFIRMATION_SHA,
            "capture archive differs from the preregistered endpoint dataset")
    acquired, probes, training_labels, probe_labels = prepare(runner.load(args.source), runner.load(args.confirmation))
    print("episodes", {arm: len(rows) for arm, rows in acquired.items()}, "four plans", len(probes))
    print("RGB matches", dict(Counter(row["family"] for row in training_labels + probe_labels if row["rgb_matched"])))
    if args.private_output:
        require(not args.private_output.exists(), "preserve previous prepared data")
        runner.save(args.private_output, {"training": acquired, "probes": probes, "source": training_labels,
                                         "confirmation": probe_labels})


if __name__ == "__main__":
    main()
