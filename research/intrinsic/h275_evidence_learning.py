"""E-17: one-contact learning on paired observations from the fixed H275 replay."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
from itertools import groupby
import json
from pathlib import Path
from statistics import mean

from .h275_evidence_summary import TARGETS, TICKS_PER_WINDOW, f32


TRAIN_TRIALS = (5, 6)
TEST_TRIAL = 7
ARMS = ("frozen", "tagged", "total", "shifted", "least_squares", "target_mean")
MAX_MAGNITUDE = 2.0
RATE = 0.25


@dataclass(frozen=True)
class Sample:
    trial: int
    tick: int
    window: int
    baseline: float
    visual: float
    total: float


def eligible(row):
    return row["electrical"] is not None and not row["electrical"]["refractory"]


def load(folder):
    replay = json.loads((folder / "replay.json").read_bytes())
    if replay["windows_per_arm"] != {"disabled": 51, "enabled": 51}:
        raise ValueError("expected the verified E-16 replay")
    transcripts = {}
    identities = {}
    for trial in replay["arms"]["enabled"]:
        index = trial["trial"]
        trace = (folder / trial["audit"]).read_bytes()
        if hashlib.sha256(trace).hexdigest() != trial["audit_sha256"]:
            raise ValueError(f"changed trace for trial {index}")
        transcript = {}
        for line in trace.splitlines():
            row = json.loads(line)
            key = row["tick"], row["target"]
            if key in transcript:
                raise ValueError(f"duplicate trace entry {key}")
            transcript[key] = row
            identity = tuple(row["sources"]), row["copy_owner"]
            if identities.setdefault(row["target"], identity) != identity:
                raise ValueError(f"changed source mapping for target {row['target']}")
        transcripts[index] = transcript
    if tuple(sorted(transcripts)) != (*TRAIN_TRIALS, TEST_TRIAL) or len(identities) != 125:
        raise ValueError("expected all three trials and both target cohorts")
    return transcripts, identities


def paired_samples(transcripts, lag):
    originals = {}
    samples = defaultdict(list)
    for trial, transcript in sorted(transcripts.items()):
        first = min(tick for tick, _ in transcript)
        for (tick, target), cue in sorted(transcript.items()):
            # Verify frozen magnitudes even for arrivals without a usable probe.
            for slot, contribution in enumerate(cue["recurrent"]):
                if not contribution:
                    continue
                contact = target, slot
                if originals.setdefault(contact, contribution) != contribution:
                    raise ValueError(f"contact {contact} drifted in the fixed tape")
                assert 0 < abs(contribution) <= MAX_MAGNITUDE
                probe = transcript.get((tick + lag, target))
                if not eligible(cue) or not probe or not eligible(probe) or not probe["visual"]:
                    continue
                baseline = f32(cue["sum"]) - contribution
                assert baseline + contribution == f32(cue["sum"])
                samples[contact].append(
                    Sample(trial, tick, (tick + lag - first) // TICKS_PER_WINDOW,
                           baseline, f32(probe["visual_drive"]), f32(probe["sum"]))
                )
    return originals, samples


def training_references(samples):
    by_target_trial = defaultdict(dict)
    for (target, _), series in samples.items():
        for sample in series:
            if sample.trial in TRAIN_TRIALS:
                by_target_trial[target, sample.trial][sample.tick] = sample.visual

    permuted = {}
    means = defaultdict(list)
    changed = 0
    for (target, trial), values in sorted(by_target_trial.items()):
        ticks = sorted(values)
        means[target].extend(values.values())
        shift = len(ticks) // 2
        for index, tick in enumerate(ticks):
            value = values[ticks[(index + shift) % len(ticks)]]
            permuted[target, trial, tick] = value
            changed += value != values[tick]
    return permuted, {target: mean(values) for target, values in means.items()}, changed


def predicted(sample, polarity, magnitude):
    return sample.baseline + polarity * magnitude


def squared_error(samples, polarity, magnitude, references):
    return mean((predicted(sample, polarity, magnitude) - reference) ** 2
                for sample, reference in zip(samples, references, strict=True))


def adapt(magnitude, evidence):
    weight = magnitude / MAX_MAGNITUDE
    target = float(evidence > 0)
    return MAX_MAGNITUDE * (weight + RATE * min(1.0, abs(evidence)) * (target - weight))


def learn(initial, polarity, training, target, permuted):
    weights = dict.fromkeys(ARMS[:-1], initial)
    for _, window in groupby(training, key=lambda sample: (sample.trial, sample.window)):
        window = tuple(window)
        references = {
            "tagged": [sample.visual for sample in window],
            "total": [sample.total for sample in window],
            "shifted": [permuted[target, sample.trial, sample.tick] for sample in window],
        }
        for arm, observed in references.items():
            previous = weights[arm]
            evidence = mean(2 * polarity * previous * (reference - predicted(sample, polarity, previous))
                            for sample, reference in zip(window, observed, strict=True))
            weights[arm] = adapt(previous, evidence)
            assert 0 <= weights[arm] <= MAX_MAGNITUDE
            assert squared_error(window, polarity, weights[arm], observed) <= (
                squared_error(window, polarity, previous, observed) + 1e-12
            )

    optimum = mean(polarity * (sample.visual - sample.baseline) for sample in training)
    weights["least_squares"] = min(MAX_MAGNITUDE, max(0.0, optimum))
    references = [sample.visual for sample in training]
    optimum_loss = squared_error(training, polarity, weights["least_squares"], references)
    assert all(
        optimum_loss <= squared_error(training, polarity, magnitude, references) + 1e-12
        for magnitude in weights.values()
    )
    return weights


def threshold_checks(transcript, fitted):
    results = {arm: Counter() for arm in ARMS[:-1]}
    for (tick, target), row in sorted(transcript.items()):
        if not eligible(row):
            continue
        replacements = {
            slot: fitted[target, slot]
            for slot, contribution in enumerate(row["recurrent"])
            if contribution and (target, slot) in fitted
        }
        if not replacements:
            continue
        electrical = row["electrical"]
        before = f32(electrical["before"])
        threshold = f32(electrical["threshold"])
        for arm, counts in results.items():
            net_pos = row["visual_drive"] + row["copy_drive"]
            net_neg = 0.0
            for slot, contribution in enumerate(row["recurrent"]):
                if slot in replacements:
                    sign = -1 if contribution < 0 else 1
                    contribution = sign * replacements[slot][arm]
                if contribution < 0:
                    net_neg -= contribution
                else:
                    net_pos += contribution
            spike = f32(before + f32(net_pos - net_neg)) >= threshold
            counts["checked"] += 1
            if spike and not row["spike"]:
                counts["added"] += 1
            elif row["spike"] and not spike:
                counts["removed"] += 1
            if spike != row["spike"] and "first_changed_tick" not in counts:
                counts["first_changed_tick"] = tick
    assert results["frozen"]["added"] == results["frozen"]["removed"] == 0
    return results


def compare(transcripts, identities, lag):
    originals, series = paired_samples(transcripts, lag)
    permuted, target_means, labels_changed = training_references(series)
    evaluated = {}
    train_losses = defaultdict(list)
    test_losses = defaultdict(list)
    by_target = defaultdict(lambda: defaultdict(list))
    probes = set()
    test_available = 0
    moved = defaultdict(list)
    fitted = {}
    cohort_contacts = defaultdict(int)

    for (target, slot), values in sorted(series.items()):
        training = [sample for sample in values if sample.trial in TRAIN_TRIALS]
        testing = [sample for sample in values if sample.trial == TEST_TRIAL]
        test_available += len(testing)
        if len(training) < 4 or len(testing) < 2:
            continue
        contact = target, slot
        contribution = originals[contact]
        polarity = -1 if identities[target][0][slot] % 5 == 0 else 1
        assert polarity * contribution > 0
        weights = learn(abs(contribution), polarity, training, target, permuted)
        fitted[contact] = weights
        cohort = "ordinary" if target in TARGETS else "copy"
        cohort_contacts[cohort] += 1
        evaluated[contact] = len(testing)
        probes.update((target, sample.tick + lag) for sample in testing)

        for arm in ARMS:
            if arm == "target_mean":
                test_errors = [(target_means[target] - sample.visual) ** 2 for sample in testing]
            else:
                magnitude = weights[arm]
                moved[arm].append(abs(magnitude - abs(contribution)))
                train_losses[arm].extend(
                    (predicted(sample, polarity, magnitude) - sample.visual) ** 2
                    for sample in training
                )
                test_errors = [(predicted(sample, polarity, magnitude) - sample.visual) ** 2
                               for sample in testing]
            test_losses["all", arm].extend(test_errors)
            test_losses[cohort, arm].extend(test_errors)
            by_target[target][arm].extend(test_errors)

    tolerance = 1e-12
    target_comparisons = {}
    for arm in ("frozen", "total", "shifted", "target_mean"):
        differences = [mean(values["tagged"]) - mean(values[arm]) for values in by_target.values()]
        target_comparisons[arm] = {
            "better": sum(delta < -tolerance for delta in differences),
            "equal": sum(abs(delta) <= tolerance for delta in differences),
            "worse": sum(delta > tolerance for delta in differences),
        }
    return {
        "contacts": len(evaluated),
        "contacts_by_cohort": dict(cohort_contacts),
        "targets": len(by_target),
        "available_test_contact_pairs": test_available,
        "evaluated_test_contact_pairs": sum(evaluated.values()),
        "distinct_test_target_probes": len(probes),
        "shifted_values": {"changed": labels_changed, "total": len(permuted)},
        "training_mse": {arm: mean(values) for arm, values in train_losses.items()},
        "test_mse": {cohort: {arm: mean(test_losses[cohort, arm]) for arm in ARMS}
                     for cohort in ("all", "ordinary", "copy")},
        "mean_magnitude_change": {arm: mean(values) for arm, values in moved.items()},
        "tagged_target_comparison": target_comparisons,
        "fixed_voltage_threshold_check": threshold_checks(transcripts[TEST_TRIAL], fitted),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    transcripts, identities = load(args.replay)
    report = {"lags": {lag: compare(transcripts, identities, lag) for lag in (1, 2)}}
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
