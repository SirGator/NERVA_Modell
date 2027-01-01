"""E-20: let confirmation decay across missing H275 observations."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path

from .h275_consolidation import archive, score
from .h275_evidence_learning import adapt, load


@dataclass
class DecayingConfirmation:
    magnitude: float
    streak: int = 0

    def observe(self, evidence):
        if evidence is None or evidence == 0:
            self.streak -= (self.streak > 0) - (self.streak < 0)
            return False
        direction = 1 if evidence > 0 else -1
        self.streak = direction * min(5, max(0, direction * self.streak) + 2)
        if abs(self.streak) < 5:
            return False
        previous = self.magnitude
        self.magnitude = adapt(previous, evidence)
        return self.magnitude != previous

    def reset_confirmation(self):
        self.streak = 0


def probe(state, reference):
    return state.observe(score(state.magnitude, reference))


def synthetic():
    initial = 0.75
    one_gap = DecayingConfirmation(initial)
    two_gaps = DecayingConfirmation(initial)
    for state, gaps in ((one_gap, 1), (two_gaps, 2)):
        for _ in range(2):
            assert not probe(state, 0.25)
        for _ in range(gaps):
            assert not state.observe(None)
        assert state.magnitude == initial
    assert probe(one_gap, 0.25)
    assert not probe(two_gaps, 0.25)
    assert two_gaps.magnitude == initial

    # A missing window can never publish a change, even after consolidation.
    first_change = one_gap.magnitude
    for _ in range(65_536):
        assert not one_gap.observe(None)
    assert one_gap.streak == 0 and one_gap.magnitude == first_change
    for _ in range(512):
        probe(one_gap, 0.25)
    assert abs(one_gap.magnitude - 0.25) < 0.001
    learned = one_gap.magnitude
    for _ in range(512):
        probe(one_gap, 0.75)
    assert abs(one_gap.magnitude - initial) < 0.001

    alternating = DecayingConfirmation(initial)
    for _ in range(64):
        assert not probe(alternating, 0.25)
        assert not probe(alternating, 1.25)
    return {
        "initial": initial,
        "third_probe_one_gap": first_change,
        "third_probe_two_gaps": two_gaps.magnitude,
        "relearned": learned,
        "after_return": one_gap.magnitude,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    transcripts, _ = load(args.replay)
    report = {
        "synthetic": synthetic(),
        "archive_ms": {
            lag * 10: {
                "strict": archive(transcripts, lag),
                "decaying": archive(transcripts, lag, DecayingConfirmation),
            }
            for lag in (1, 2)
        },
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
