"""Verify fixed local magnitude transport on the published interior probes."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from subprocess import run

from action_effect.active_blender.debian_viewport.parallax import (
    prospective_choice, step_evidence, step_forecast as study,
)
from action_effect.active_blender.debian_viewport.parallax.step_confirmation import interior
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner


ARMS = (("carry", "intact"), ("sham", "intact"), ("carry", "frozen"), ("carry", "cut_receipt"))
EARLY_FIELDS = ("early", "forecast")
PHYSICAL_FIELDS = ("late", "outcome")
SOURCE_FIELDS = ("copies", "prefix", "prefix_fields", "receipt_count", "weight_changes", "local_evidence")


def simulate(binary, training, probes, arms):
    def replay(arm):
        relay, control = arm
        job = {"architecture": "cohort", "evidence": "three_state", "control": control,
               "magnitude_relay": relay, "training": training, "probes": probes}
        child = run([binary], input=json.dumps(job), text=True, capture_output=True, timeout=900)
        require(child.returncode == 0, f"{arm}: {child.stderr}")
        return arm, json.loads(child.stdout)

    with ThreadPoolExecutor(max_workers=len(arms)) as executor:
        return dict(executor.map(replay, arms))


def compare(binary, old, new, reference):
    source = study.prepare(old)["source"]
    training = study.training_cases(old, source)
    labels = [row for pair in interior.extract(new) for row in pair]
    split = interior.verify_input_separation(old, new, source, labels)
    require(split == reference["input_separation"], "physical learning, probes or archived split changed")
    plotted = [study.spec(row, new) for row in labels]
    blind = [row | {"c": None} for row in plotted]
    native = simulate(binary, training, blind + plotted, ARMS)
    carry, sham = [native[mode, "intact"] for mode in ("carry", "sham")]
    for sample, reference_sample in zip(carry["training"], sham["training"], strict=True):
        require(all(sample[key] == reference_sample[key] for key in SOURCE_FIELDS + PHYSICAL_FIELDS)
                and sample["cohort_audit"]["active_routes"] == reference_sample["cohort_audit"]["active_routes"],
                "readout unexpectedly changed learning, native route recruitment or real motion")
    inventory = {key: carry[key] for key in ("cells", "contacts", "regions")}
    outcomes = {}
    for (relay, control), raw in native.items():
        require(raw["magnitude_relay"] == relay and raw["control"] == control and
                all(raw[key] == value for key, value in inventory.items()),
                "same-budget cohort or specified treatment mismatch")
        rows = []
        prior = reference["arms"][control]["rows"]
        for label, probe, actual, original in zip(
                labels, raw["probes"][:len(labels)], raw["probes"][len(labels):], prior, strict=True):
            require(all(probe[key] == actual[key] for key in EARLY_FIELDS) and not probe["outcome"] and
                    actual["outcome"] == original["observed"] and actual["late"] == original["late"],
                    "readout used C or changed native late perception")
            if relay == "sham":
                require(all(probe[key] == original[key] for key in EARLY_FIELDS) and
                        probe["cohort_audit"] == original["cohort"],
                        "matched sham changed the original native forecast")
            if control != "intact":
                require(not probe["forecast"] and not any(probe["early"].values()),
                        "carry relay forecast without acquired direction")
            aperture = new["panels"][label["b"]]
            rows.append(label | {"blind": study.read(probe["early"], label, new, aperture),
                                 "seen": study.read(actual["late"], label, new, aperture),
                                 "cohort": probe["cohort_audit"], "early": probe["early"],
                                 "forecast": probe["forecast"]})
        outcomes[relay + "/" + control] = {"rows": rows, "blind": interior.summarize(rows, "blind"),
                                           "seen": interior.summarize(rows, "seen"),
                                           "native_sha256": runner.digest(raw)}
    before, after = [outcomes[key]["blind"] for key in ("sham/intact", "carry/intact")]
    sign = after["paired_sign"] >= 5 and all(after[key]["sign"] >= 5 for key in interior.CLASSES)
    joint = sign and all(after[key]["joint"] >= 4 and after[key]["joint"] > before[key]["joint"]
                         for key in interior.CLASSES)
    return {"inventory": inventory, "input_separation": split, "arms": outcomes,
            "sign_gate": sign, "joint_gate": joint}


def compare_sizes(binary, old, new):
    data = step_evidence.confirmation_corpus(old, new)
    families = study.prepare(data, allow_observed_prefix_mismatch=True)
    training = study.training_cases(data, families["source"])
    labels = [row for row in families["heldout"] if row["prefix_exact"]]
    require(len(labels) == 30, "expected the 15 published exact pairs")
    probes = [study.spec(row, data) | {"c": None} for row in labels]
    native = simulate(binary, training, probes, ARMS[:2])
    apertures = study.anchors(labels, data)
    output = {}
    for (mode, _), record in native.items():
        rows = [label | {"result": study.read(probe["early"], label, data,
                                               apertures[study.pair_key(label)]),
                         "cohort": probe["cohort_audit"]}
                for label, probe in zip(labels, record["probes"], strict=True)]
        require(all(not probe["outcome"] for probe in record["probes"]), "a blind size probe received C")
        pairs = study.pairs(rows)
        output[mode] = {"rows": rows, "pairs": pairs, "larger": sum(p["verdict"] == "larger" for p in pairs),
                        "native_sha256": runner.digest(record),
                        "inventory": {key: record[key] for key in ("cells", "contacts", "regions")}}
    require(output["carry"]["inventory"] == output["sham"]["inventory"], "unequal size control budgets")
    require(output["sham"]["larger"] == len(labels) // 2, "sham changed the previous equal-prefix size results")
    return {"arms": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "confirmation", "binary", "reference", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--binary-sha256", required=True)
    parser.add_argument("--verify-against", type=Path)
    parser.add_argument("--assay", choices=("interior", "unequal"), default="interior")
    args = parser.parse_args()
    pins = ((args.source, prospective_choice.SOURCE_SHA),
            (args.confirmation, prospective_choice.CONFIRMATION_SHA),
            (args.binary, args.binary_sha256),
            (args.reference, "2757f427cc4b7eecf6a1d1672b7b40fd62421b00e7a2d289ab2fb7c5dc768c1b"))
    require(not args.output.exists() and all(fingerprint(path) == digest for path, digest in pins),
            "unexpected native binary, capture provenance or existing destination")
    data = args.binary.resolve(), runner.load(args.source), runner.load(args.confirmation)
    result = (compare(*data, runner.load(args.reference)) if args.assay == "interior"
              else compare_sizes(*data)) | {"inputs": [digest for _, digest in pins]}
    require(all(fingerprint(path) == digest for path, digest in pins), "inputs changed during replay")
    if args.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(args.verify_against)),
                "magnitude carry replay differed")
    runner.save(args.output, result)
    for name, arm in result["arms"].items():
        print(name, arm.get("blind", arm.get("larger")), flush=True)
    if args.assay == "interior":
        print(result["inventory"], "gates", result["sign_gate"], result["joint_gate"], flush=True)


if __name__ == "__main__":
    main()
