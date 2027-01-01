"""E-19: consecutive confirmation for a separate prediction coefficient."""
import argparse
from dataclasses import dataclass
from itertools import groupby
import json
from pathlib import Path
from statistics import mean

from .h275_evidence_learning import (
    TRAIN_TRIALS, TEST_TRIAL, adapt, load, paired_samples, predicted,
)

CONFIRMATIONS = 3


@dataclass
class Consolidated:
    magnitude: float
    streak: int = 0

    def reset_confirmation(self):
        self.streak = 0

    def observe(self, evidence):
        if evidence is None or evidence == 0:
            self.reset_confirmation()
            return False
        direction = 1 if evidence > 0 else -1
        length = abs(self.streak) + 1 if self.streak * direction > 0 else 1
        self.streak = direction * min(CONFIRMATIONS, length)
        if abs(self.streak) < CONFIRMATIONS:
            return False
        previous = self.magnitude
        self.magnitude = adapt(previous, evidence)
        return self.magnitude != previous


def score(magnitude, reference):
    return 2 * magnitude * (reference - magnitude)


def synthetic():
    initial = 0.75
    state = Consolidated(initial)
    single = adapt(initial, score(initial, 0.25))
    for _ in range(2):
        assert not state.observe(score(state.magnitude, 0.25))
        assert state.magnitude == initial
    assert state.observe(score(state.magnitude, 0.25))
    third = state.magnitude
    for _ in range(512):
        state.observe(score(state.magnitude, 0.25))
    reversed_value = state.magnitude
    assert abs(reversed_value - 0.25) < 0.001
    for _ in range(65_536):
        state.observe(None)
    assert state.magnitude == reversed_value and not state.streak
    for _ in range(512):
        state.observe(score(state.magnitude, 0.75))
    assert abs(state.magnitude - initial) < 0.001

    alternating = Consolidated(initial)
    for _ in range(64):
        alternating.observe(score(alternating.magnitude, 0.25))
        alternating.observe(score(alternating.magnitude, 1.25))
    assert alternating.magnitude == initial

    sparse = Consolidated(initial)
    for _ in range(64):
        sparse.observe(score(sparse.magnitude, 0.25))
        sparse.observe(None)
    assert sparse.magnitude == initial
    return {
        "initial": initial,
        "immediate_single_outlier": single,
        "consolidated_single_or_double_outlier": initial,
        "after_third": third,
        "relearned": reversed_value,
        "after_return": state.magnitude,
    }


def archive(transcripts, lag, state_type=Consolidated):
    originals, series = paired_samples(transcripts, lag)
    errors = {"frozen": [], "immediate": [], "consolidated": []}
    contacts = changed_contacts = eligible_windows = changed_windows = 0
    for contact, samples in sorted(series.items()):
        training = [sample for sample in samples if sample.trial in TRAIN_TRIALS]
        testing = [sample for sample in samples if sample.trial == TEST_TRIAL]
        if len(training) < 4 or len(testing) < 2:
            continue
        contacts += 1
        signed = originals[contact]
        polarity = -1 if signed < 0 else 1
        initial = immediate = abs(signed)
        state = state_type(initial)
        previous = None
        for key, window in groupby(training, key=lambda sample: (sample.trial, sample.window)):
            if previous is None or previous[0] != key[0]:
                state.reset_confirmation()
            else:
                for _ in range(previous[1] + 1, key[1]):
                    state.observe(None)
            batch = tuple(window)
            eligible_windows += 1
            immediate = adapt(immediate, mean(
                2 * polarity * immediate * (sample.visual - predicted(sample, polarity, immediate))
                for sample in batch
            ))
            changed_windows += state.observe(mean(
                2 * polarity * state.magnitude
                * (sample.visual - predicted(sample, polarity, state.magnitude))
                for sample in batch
            ))
            previous = key
        changed_contacts += state.magnitude != initial
        for arm, gain in (
            ("frozen", initial), ("immediate", immediate), ("consolidated", state.magnitude),
        ):
            errors[arm].extend(
                (predicted(sample, polarity, gain) - sample.visual) ** 2 for sample in testing
            )

    return {
        "contacts": contacts,
        "changed_contacts": changed_contacts,
        "eligible_windows": eligible_windows,
        "changed_windows": changed_windows,
        "test_pairs": len(errors["frozen"]),
        "test_mse": {arm: mean(values) for arm, values in errors.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    transcripts, _ = load(args.replay)
    report = {
        "synthetic": synthetic(),
        "archive_ms": {lag * 10: archive(transcripts, lag) for lag in (1, 2)},
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
