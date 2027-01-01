"""Compare a separate prediction readout with direct weight publication on E-17."""
import argparse
import json
from pathlib import Path
from statistics import mean

from .h275_evidence_learning import (
    TRAIN_TRIALS, TEST_TRIAL, eligible, learn, load, paired_samples, training_references,
)
from .h275_evidence_summary import f32


def compare(transcripts, lag):
    originals, series = paired_samples(transcripts, lag)
    permuted, _, _ = training_references(series)
    fitted = {}
    probes = {}
    for contact, samples in sorted(series.items()):
        training = [sample for sample in samples if sample.trial in TRAIN_TRIALS]
        testing = [sample for sample in samples if sample.trial == TEST_TRIAL]
        if len(training) >= 4 and len(testing) >= 2:
            signed = originals[contact]
            fitted[contact] = learn(
                abs(signed), -1 if signed < 0 else 1, training, contact[0], permuted
            )["tagged"]
            for sample in testing:
                probes[sample.tick, contact[0]] = sample.visual

    unchanged_errors, prediction_errors = [], []
    direct_flips = separate_flips = eligible_ticks = 0
    for (tick, target), row in sorted(transcripts[TEST_TRIAL].items()):
        if not eligible(row):
            continue
        positive = row["visual_drive"] + row["copy_drive"]
        negative = 0.0
        changed = False
        for slot, contribution in enumerate(row["recurrent"]):
            if contribution and (target, slot) in fitted:
                magnitude = fitted[target, slot]
                contribution = -magnitude if contribution < 0 else magnitude
                changed = True
            if contribution < 0:
                negative -= contribution
            else:
                positive += contribution
        if not changed:
            continue
        eligible_ticks += 1
        prediction = f32(positive - negative)
        transmission = f32(row["sum"])
        before = f32(row["electrical"]["before"])
        threshold = f32(row["electrical"]["threshold"])
        direct_flips += (f32(before + prediction) >= threshold) != row["spike"]
        separate_flips += (f32(before + transmission) >= threshold) != row["spike"]
        if (tick, target) in probes:
            reference = probes[tick, target]
            unchanged_errors.append((transmission - reference) ** 2)
            prediction_errors.append((prediction - reference) ** 2)
    assert len(prediction_errors) == len(probes)
    assert separate_flips == 0
    return {
        "contacts": len(fitted),
        "target_probes": len(probes),
        "baseline_mse": mean(unchanged_errors),
        "separate_prediction_mse": mean(prediction_errors),
        "checked_integrations": eligible_ticks,
        "direct_transmission_flips": direct_flips,
        "separate_transmission_flips": separate_flips,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    transcripts, _ = load(args.replay)
    report = {10 * lag: compare(transcripts, lag) for lag in (1, 2)}
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
