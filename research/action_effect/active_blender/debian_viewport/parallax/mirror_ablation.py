"""Compare native motor choices with and without local mirror inhibition."""

import argparse
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import prospective_choice as study

READOUTS = ("balanced", "excitation_only")


def compare(binary, source, confirmation):
    training, probes, _, labels = study.prepare(source, confirmation)
    results = {mode: study.acquire(binary, training, probes, labels, confirmation, mode)
               for mode in READOUTS}
    arms = [results[mode]["arms"] for mode in READOUTS]
    changes = {name: [] for name in study.ARMS}
    for arm, records in changes.items():
        balanced, control = (result[arm] for result in arms)
        require({k: v for k, v in balanced["init"].items() if k != "motor_readout"} ==
                {k: v for k, v in control["init"].items() if k != "motor_readout"},
                "ablation changed the inventory or acquisition")
        for with_mirror, without_mirror in zip(balanced["cases"], control["cases"], strict=True):
            for mode in ("intact", "cut"):
                original, altered = with_mirror[mode], without_mirror[mode]
                require(all(original[key] == altered[key] for key in ("prepared_us", "route_spikes")),
                        "mirror intervention changed motor preparation or upstream forecast counts")
                for a, b in zip(original["readiness_input"], altered["readiness_input"], strict=True):
                    require((a["excitation"], a["excitatory_arrivals"]) ==
                            (b["excitation"], b["excitatory_arrivals"]) and
                            b["inhibition"] == b["inhibitory_arrivals"] == 0,
                            "mirror intervention changed excitation or delivered residual inhibition")
            original, altered = with_mirror["intact"], without_mirror["intact"]
            records.append({"scene": with_mirror["physical"]["scene"],
                            "endpoint": with_mirror["physical"]["endpoint"],
                            "expected": with_mirror["expected"],
                            "balanced": original["action"], "excitation_only": altered["action"],
                            "balanced_quorums_us": original["quorum_us"],
                            "excitation_only_quorums_us": altered["quorum_us"]})
    return {"changes": changes, "modes": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "confirmation", "binary", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--binary-sha256", required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), "preserve previous motor results")
    require(fingerprint(args.source) == study.SOURCE_SHA and
            fingerprint(args.confirmation) == study.CONFIRMATION_SHA and
            fingerprint(args.binary) == args.binary_sha256, "changed capture archive or executable")
    report = compare(args.binary.resolve(), runner.load(args.source), runner.load(args.confirmation)) | {
        "binary": args.binary_sha256, "source": study.SOURCE_SHA, "confirmation": study.CONFIRMATION_SHA}
    if args.verify_against:
        require(runner.encode(report) == runner.encode(runner.load(args.verify_against)),
                "mirror ablation replay diverged")
    runner.save(args.output, report)
    print({mode: result["paired_matches"] for mode, result in report["modes"].items()}, flush=True)


if __name__ == "__main__":
    main()
