"""Replay matched physical interior motion with the third frame withheld."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import forecast, prospective_choice, step_forecast as study


BINARY = "2e9dd12ae459e32f04d112c58c807e8e375395bf2d3ed525ed6395454f49e76e"
PAIRS = (((2, 3), (11, 12)), ((53, 54), (46, 47)), ((30, 31), (55, 56)))
CLASSES = ("return", "continue")
CONTROLS = ("intact", "frozen", "cut_receipt")


def extract(corpus):
    pulses = {tuple(row["pair"]): row["pulse"] for row in corpus["phasic"]}
    keys = {"right": 0, "down": 1, "left": 2, "up": 3}
    pairs = []
    for session in corpus["sessions"]:
        steps = {row["step"]: row for row in session["rows"]}
        for pair in PAIRS:
            histories = []
            for kind, sequence in zip(CLASSES, pair, strict=True):
                first, second = (steps[step] for step in sequence)
                a, b, c = first["before"], first["after"], second["after"]
                arrival, origin = first["after_pose"], first["before_pose"]
                destination = second["after_pose"]
                port = keys[second["key"]]
                require(sequence[1] == sequence[0] + 1 and b == second["before"] and
                        0 < abs(arrival) < 6 and arrival == second["before_pose"] and
                        first["after_pose"] - origin == study.PORTS[keys[first["key"]]] and
                        destination - arrival == study.PORTS[port] and
                        (origin == destination) == (kind == "return") and
                        bool(pulses[b, c]) and len(first["reports"]) == len(second["reports"]) == 2,
                        "planned physical execution was not present")
                for grid in ("stimuli", "coarse"):
                    require(corpus[grid][b] != corpus[grid][c] and
                            (corpus[grid][a] == corpus[grid][c]) == (kind == "return"),
                            "camera movement or encoded return altered the fixed proof case")
                require((a == c) == (kind == "return"), "return or continuation RGB mismatch")
                histories.append({"scene": session["scene"], "kind": kind, "steps": sequence,
                                  "poses": [origin, arrival, destination], "a": a, "b": b, "c": c,
                                  "port2": port, "phasic_pulses": len(pulses[b, c])})
            ret, onward = histories
            require(ret["a"] == onward["a"] and ret["b"] == onward["b"] and
                    study.PORTS[ret["port2"]] == -study.PORTS[onward["port2"]],
                    "the fixed, RGB-identical matched prefix or equal action dose is missing")
            pairs.append(histories)
    require(len(pairs) == 6 and {pair[0]["scene"] for pair in pairs} == set(study.DEPTHS),
            "incomplete prespecified two-scene matrix")
    return pairs


def verify_input_separation(old, new, trained, tested):
    train_frames = {row[key] for row in trained for key in "abc"}
    test_frames = {row[key] for row in tested for key in "abc"}
    require(not train_frames & test_frames, "training repeated a tested RGB image")
    stats = {"rgb": [len(train_frames), len(test_frames)]}
    for grid in ("stimuli", "coarse"):
        training, training_support = forecast.picture_sets(old[grid][frame] for frame in train_frames)
        testing, testing_support = forecast.picture_sets(new[grid][frame] for frame in test_frames)
        require(not (training & testing or training_support & testing_support),
                "training repeated a tested receptor code or support")
        stats[grid] = [len(training), len(testing)]
    return stats


def summarize(rows, key):
    stats = {}
    for kind in CLASSES:
        scores = [row[key] for row in rows if row["kind"] == kind]
        correct_sign = [x["signed_spikes"][0] > x["signed_spikes"][1] for x in scores]
        stats[kind] = {"tested": len(scores), "sign": sum(correct_sign),
                       "joint": sum(ok and x["rank"] == "correct"
                                    for ok, x in zip(correct_sign, scores, strict=True))}
    stats["paired_sign"] = sum(
        all(row[key]["signed_spikes"][0] > row[key]["signed_spikes"][1] for row in pair)
        for pair in zip(rows[::2], rows[1::2], strict=True)
    )
    return stats


def compare(binary, old, new):
    trained = study.prepare(old)["source"]
    training = study.training_cases(old, trained)
    labels = [row for pair in extract(new) for row in pair]
    separation = verify_input_separation(old, new, trained, labels)
    captured = [study.spec(row, new) for row in labels]
    blind = [row | {"c": None} for row in captured]
    require(len(training) == 96, "historical curriculum changed")

    def run(control):
        record = study.run_native(binary, "cohort", control, training, blind + captured,
                                  evidence="three_state")
        require(len(record["training"]) == len(training) and
                len(record["probes"]) == len(blind) + len(captured), "incomplete native replay")
        rows = []
        traces = record["probes"]
        for label, probe, actual in zip(labels, traces[:len(blind)], traces[len(blind):], strict=True):
            require(probe["forecast"] == actual["forecast"] and probe["early"] == actual["early"] and
                    not probe["outcome"] and not any(probe["late"].values()) and actual["outcome"] and
                    all(event["time_us"] <= forecast.EARLY_US
                        for field in probe["early"].values() for event in field),
                    "early forecast depended on C or the subsequent observation was missing")
            aperture = new["panels"][label["b"]]
            rows.append(label | {"blind": study.read(probe["early"], label, new, aperture),
                                 "seen": study.read(actual["late"], label, new, aperture),
                                 "persist": study.read(forecast.persist(probe["prefix"]),
                                                       label, new, aperture),
                                 "early": probe["early"], "late": actual["late"],
                                 "forecast": probe["forecast"], "observed": actual["outcome"],
                                 "cohort": probe["cohort_audit"]})
        return control, {"rows": rows, "blind": summarize(rows, "blind"), "seen": summarize(rows, "seen"),
                         "persist": summarize(rows, "persist"),
                         "inventory": {key: record[key] for key in ("cells", "contacts", "regions")},
                         "native_sha256": runner.digest(record)}

    with ThreadPoolExecutor(max_workers=3) as executor:
        arms = dict(executor.map(run, CONTROLS))
    require(all(row["inventory"] == arms["intact"]["inventory"] for row in arms.values()),
            "controls use different anatomical budgets")
    learned = arms["intact"]["blind"]
    sign = learned["paired_sign"] >= 5 and all(
        learned[kind]["sign"] >= 5 and all(learned[kind]["sign"] > arms[c]["blind"][kind]["sign"]
                                          for c in CONTROLS[1:]) for kind in CLASSES
    )
    joint = sign and all(
        learned[kind]["joint"] >= 4 and all(learned[kind]["joint"] > arms[c]["blind"][kind]["joint"]
                                           for c in CONTROLS[1:]) for kind in CLASSES
    )
    return {"episodes": len(training), "input_separation": separation, "arms": arms,
            "sign_gate": sign, "joint_gate": joint}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "confirmation", "binary", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    pins = ((args.source, prospective_choice.SOURCE_SHA),
            (args.confirmation, prospective_choice.CONFIRMATION_SHA), (args.binary, BINARY))
    require(not args.output.exists() and all(fingerprint(path) == digest for path, digest in pins),
            "unexpected native binary, capture provenance or existing destination")
    result = compare(args.binary.resolve(), runner.load(args.source), runner.load(args.confirmation)) | {
        "binary": BINARY, "source": prospective_choice.SOURCE_SHA,
        "confirmation": prospective_choice.CONFIRMATION_SHA}
    require(all(fingerprint(path) == digest for path, digest in pins), "inputs changed during replay")
    if args.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(args.verify_against)),
                "interior replay differs from the recorded result")
    runner.save(args.output, result)
    for name, arm in result["arms"].items():
        print(name, "blind", arm["blind"], "seen", arm["seen"], "persist", arm["persist"])
    print("gates", result["sign_gate"], result["joint_gate"], flush=True)


if __name__ == "__main__":
    main()
