"""Verify exact native coexistence of both movement readouts on archived stimuli."""

import argparse
from pathlib import Path

from action_effect.active_blender.debian_viewport.parallax import (
    prospective_choice, step_evidence, step_forecast as study,
)
from action_effect.active_blender.debian_viewport.parallax.step_confirmation import interior
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from magnitude_replay import simulate


REFERENCE = "76c2475f40b7c248eec0db6a1dd4f4ec10d1040d7f5ede61678f7b97d9a5f791"
ARMS = (("dual", "intact"), ("dual_sham", "intact"), ("dual", "frozen"), ("dual", "cut_receipt"))
STANDALONES = (("sham", "intact"), ("carry", "intact"))
SILENT = {"forecast": [], "early": {"fast": [], "slow": []}, "routed_events": 0}
INVENTORY = ("cells", "contacts", "regions")


def parallel_reference(trace):
    return {"forecast": trace["forecast"], "early": trace["early"],
            "routed_events": trace["cohort_audit"]["routed_events"]}


def verify(arms, references, count):
    plain, carry = (references[key] for key in STANDALONES)
    budget = {key: arms[ARMS[0]][key] for key in INVENTORY}
    for (mode, control), raw in arms.items():
        require(raw["magnitude_relay"] == mode and raw["control"] == control and
                all(raw[key] == value for key, value in budget.items()), "mismatched anatomy or treatment")
        for stage, length in (("training", 96), ("probes", 2 * count)):
            require(len(raw[stage]) == len(plain[stage]) == len(carry[stage]) == length,
                    "incomplete exposure or probe record")
            for trace, old, fixed in zip(raw[stage], plain[stage], carry[stage], strict=True):
                require(trace["outcome"] == old["outcome"] and trace["late"] == old["late"],
                        "readout changed actual visual processing")
                if control == "intact":
                    require({k: v for k, v in trace.items() if k != "parallel"} == old,
                            "primary native trace or learning history changed")
                    expected = parallel_reference(fixed) if mode == "dual" else SILENT
                    require(trace["parallel"] == expected, "parallel native trace changed")
                elif stage == "probes":
                    require(not trace["forecast"] and not any(trace["early"].values()) and
                            trace["parallel"] == SILENT, "probe activity without acquired direction")
        for blind, seen in zip(raw["probes"][:count], raw["probes"][count:], strict=True):
            require(not blind["outcome"] and not any(blind["late"].values()) and
                    all(blind[key] == seen[key] for key in ("forecast", "early", "parallel")),
                    "later receipt altered a withheld forecast")
    return budget


def compare(binary, reference, source, confirmation):
    dataset = step_evidence.confirmation_corpus(source, confirmation)
    families = study.prepare(dataset, allow_observed_prefix_mismatch=True)
    trained = families["source"]
    training = study.training_cases(dataset, trained)
    interiors = [row for pair in interior.extract(confirmation) for row in pair]
    sizes = [row for row in families["heldout"] if row["prefix_exact"]]
    require(len(interiors) == 12 and len(sizes) == 30, "unexpected physical probe panels")
    labels = interiors + sizes
    split = interior.verify_input_separation(source, confirmation, trained, labels)
    measured = [study.spec(row, dataset) for row in labels]
    probes = [row | {"c": None} for row in measured] + measured
    native = simulate(binary, training, probes, ARMS)
    old = simulate(reference, training, probes, STANDALONES)
    inventory = verify(native, old, len(labels))
    apertures = study.anchors(sizes, dataset)
    record = native[ARMS[0]]
    equal_rows, unequal_rows = [], []
    for idx, (label, trace) in enumerate(zip(labels, record["probes"][:len(labels)], strict=True)):
        equal = idx < len(interiors)
        aperture = dataset["panels"][label["b"]] if equal else apertures[study.pair_key(label)]
        scored = label | {"learned": study.read(trace["early"], label, dataset, aperture),
                          "carried": study.read(trace["parallel"]["early"], label, dataset, aperture),
                          "early": trace["early"], "forecast": trace["forecast"], "parallel": trace["parallel"]}
        (equal_rows if equal else unequal_rows).append(scored)
    many = {}
    summary = {}
    for name in ("learned", "carried"):
        many[name] = study.pairs([row | {"result": row[name]} for row in unequal_rows])
        summary[name] = {
            "equal": interior.summarize(equal_rows, name),
            "unequal": sum(row["verdict"] == "larger" for row in many[name]),
        }
    return {"inventory": inventory, "input_separation": split, "training": len(training),
            "technical_trials": len(labels), "summary": summary, "equal_rows": equal_rows,
            "unequal_rows": unequal_rows, "unequal_pairs": many,
            "native_sha256": {"/".join(key): runner.digest(row) for key, row in (native | old).items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "confirmation", "binary", "reference", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--binary-sha256", required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    pins = ((args.source, prospective_choice.SOURCE_SHA),
            (args.confirmation, prospective_choice.CONFIRMATION_SHA),
            (args.binary, args.binary_sha256), (args.reference, REFERENCE))
    require(not args.output.exists() and all(fingerprint(path) == digest for path, digest in pins),
            "unexpected native binary, capture provenance or existing destination")
    report = compare(args.binary.resolve(), args.reference.resolve(),
                     runner.load(args.source), runner.load(args.confirmation)) | {
                         "inputs": [digest for _, digest in pins],
                     }
    require(all(fingerprint(path) == digest for path, digest in pins), "inputs changed during replay")
    if args.verify_against:
        require(runner.encode(report) == runner.encode(runner.load(args.verify_against)),
                "parallel replay differed")
    runner.save(args.output, report)
    print(report["technical_trials"], "withheld matches", report["inventory"], report["summary"], flush=True)


if __name__ == "__main__":
    main()
