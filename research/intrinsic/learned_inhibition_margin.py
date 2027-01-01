"""E-24: grow inhibitory pathways using the measured readout margin."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


PATTERNS = tuple(product((0, 1), repeat=2))
CANDIDATES = ("background", "source_0", "source_1")
TRAIN = tuple((bits, b, F(0), F(0)) for bits, b in product(PATTERNS, (F(0), F(5, 4))))
TEST = tuple(
    (bits, b, own_noise, cross_noise)
    for bits, b, own_noise, cross_noise in product(
        PATTERNS, (F(0), F(9, 8), F(11, 8)), (-F(1, 16), F(1, 16)), (-F(1, 16), F(1, 16))
    )
)
CONFIRMATION_PANELS = tuple(
    tuple((bits, b, F(0), F(0)) for bits, b in product(PATTERNS, (F(0), F(level, 16))))
    for level in (19, 20, 21)
)


def potential(output, sample, pathways, uniform):
    bits, background, own_noise, cross_noise = sample
    inhibited = F(0)
    for path in pathways:
        if path == "background":
            inhibited += F(5, 4) if background else 0
        else:
            inhibited += F(1, 2) * bits[int(path[-1])]
    return (background + bits[output] * (1 + own_noise)
            + bits[1 - output] * (F(1, 2) + cross_noise) - inhibited - uniform)


def fit_threshold(output, pathways, uniform, panel=TRAIN):
    low_positive = min(potential(output, s, pathways, uniform) for s in panel if s[0][output])
    high_negative = max(potential(output, s, pathways, uniform) for s in panel if not s[0][output])
    return (low_positive - high_negative) / 2, (low_positive + high_negative) / 2


def grow(output):
    pathways = ()
    history = []
    while True:
        current, threshold = fit_threshold(output, pathways, 0)
        remaining = tuple(name for name in CANDIDATES if name not in pathways)
        scores = {name: fit_threshold(output, (*pathways, name), 0)[0] for name in remaining}
        improving = [
            name for name in remaining
            if all(
                fit_threshold(output, (*pathways, name), 0, panel)[0]
                > fit_threshold(output, pathways, 0, panel)[0]
                for panel in CONFIRMATION_PANELS
            )
        ]
        if not improving:
            return pathways, current, threshold, history

        selected = max(improving, key=scores.__getitem__)
        pathways = (*pathways, selected)
        history.append({"path": selected, "confirmed_panel_comparisons": len(CONFIRMATION_PANELS),
                        "margin_after": float(scores[selected])})


def evaluate(pathways, thresholds, uniform):
    correct = 0
    worst_margin = min(
        (potential(output, sample, pathways[output], uniform) - thresholds[output])
        * (1 if sample[0][output] else -1)
        for sample in TEST for output in (0, 1)
    )
    for sample in TEST:
        mask = tuple(potential(output, sample, pathways[output], uniform) >= thresholds[output]
                     for output in (0, 1))
        correct += mask == sample[0]
    return {"correct_masks": correct, "worst_test_margin": float(worst_margin)}


def run():
    learned = tuple(grow(output) for output in (0, 1))
    pathways, margins, thresholds, history = zip(*learned, strict=True)
    assert pathways == (("background", "source_1"), ("background", "source_0"))
    assert margins == (F(1, 2), F(1, 2))
    evaluated = evaluate(pathways, thresholds, 0)
    assert evaluated == {"correct_masks": len(TEST), "worst_test_margin": 0.25}
    fitted_uniform = tuple(fit_threshold(output, (), F(1, 2)) for output in (0, 1))
    uniform_margins, uniform_thresholds = zip(*fitted_uniform, strict=True)
    return {
        "test_masks": len(TEST),
        "learned": {
            **evaluated, "training_margins": [float(x) for x in margins],
            "thresholds": [float(x) for x in thresholds], "formation": history,
        },
        "uniform": {
            **evaluate(((), ()), uniform_thresholds, F(1, 2)),
            "training_margins": [float(x) for x in uniform_margins],
            "thresholds": [float(x) for x in uniform_thresholds],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as stream:
        json.dump(run(), stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
