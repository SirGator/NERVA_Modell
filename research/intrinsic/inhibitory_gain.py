"""E-25: infer one inhibitory gain at a time from local voltage extrema."""
import argparse
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

from .learned_inhibition_margin import CANDIDATES, PATTERNS


@dataclass(frozen=True)
class Trial:
    active: tuple[int, ...]
    target: int
    drive: F

    def voltage(self, gains):
        return self.drive - sum(g * x for g, x in zip(gains, self.active, strict=True))


@dataclass(frozen=True)
class Extrema:
    p0: F
    p1: F
    n0: F
    n1: F

    def gap(self, gain):
        return min(self.p0, self.p1 - gain) - max(self.n0, self.n1 - gain)

    def proposal(self):
        return max(F(0), min(self.p1 - self.p0, self.n1 - self.n0))


def measure(panel, path, gains):
    """Reduce the observed (arrival, target, voltage) stream to four values."""
    bounds = {}
    for row in panel:
        x, y = row.active[path], row.target
        without = row.voltage(gains) + gains[path] * x
        extreme = min if y else max
        bounds[x, y] = extreme(bounds.get((x, y), without), without)
    if len(bounds) != 4:
        return None
    return Extrema(bounds[0, 1], bounds[1, 1], bounds[0, 0], bounds[1, 0])


def calibrate(panels, initial):
    """Propose on the first panel. All three must favor the same edit."""
    if len(panels) != 3:
        raise ValueError("expected nominal panel and two confirmation panels")
    gains = list(initial)
    remaining = list(range(len(gains)))
    history = []
    while remaining:
        options = []
        for path in remaining:
            evidence = [measure(panel, path, gains) for panel in panels]
            if None in evidence:
                continue
            proposed = evidence[0].proposal()
            improvements = [e.gap(proposed) - e.gap(gains[path]) for e in evidence]
            if min(improvements) > 0:
                options.append((path, proposed, improvements))
        if not options:
            break
        path, gain, improvements = max(options, key=lambda option: option[2][0])
        history.append({"path": path, "before": gains[path], "after": gain,
                        "gap_improvements": improvements})
        gains[path] = gain
        remaining.remove(path)
    return tuple(gains), history


def readout(panel, gains):
    positive = min(row.voltage(gains) for row in panel if row.target)
    negative = max(row.voltage(gains) for row in panel if not row.target)
    return positive - negative, (positive + negative) / 2


# Only the input generator and controls know the meaning of the candidate bits.
BASE = (F(5, 4), F(1, 2))
STEP = F(1, 16)


def panel_for(output, background, cross, test=False):
    levels = (0, background - 2 * STEP, background + 2 * STEP) if test else (0, background)
    noise = (-STEP, STEP) if test else (F(0),)
    return tuple(
        Trial((int(b != 0), *bits), bits[output],
              b + bits[output] * (1 + own_noise) + bits[1 - output] * (cross + cross_noise))
        for bits, b, own_noise, cross_noise in product(PATTERNS, levels, noise, noise)
    )


def fixed_control(panel):
    """Allow every subset of the original E-24 contacts and refit the midpoint."""
    choices = product((0, BASE[0]), (0, BASE[1]), (0, BASE[1]))
    return max(choices, key=lambda gains: readout(panel, gains)[0])


def evaluate(training, tests, weights):
    fits = [readout(panel, gains) for panel, gains in zip(training, weights, strict=True)]
    gaps, thresholds = zip(*fits, strict=True)
    correct = 0
    margins = []
    for rows in zip(*tests, strict=True):
        matches = []
        for trial, gains, threshold in zip(rows, weights, thresholds, strict=True):
            delta = trial.voltage(gains) - threshold
            matches.append((delta >= 0) == trial.target)
            margins.append(delta if trial.target else -delta)
        correct += all(matches)
    return {"gains": weights, "thresholds": thresholds, "training_gaps": gaps,
            "correct_masks": correct, "test_masks": len(tests[0]), "worst_test_margin": min(margins)}


def phase(background, cross, previous):
    training, tests, weights, history = [], [], [], []
    for output, initial in enumerate(previous):
        panels = [panel_for(output, background + shift, cross) for shift in (0, -STEP, STEP)]
        gains, edits = calibrate(panels, initial)
        own, competitor = 1 + output, 1 + (1 - output)
        assert measure(panels[0], own, gains) is None
        assert gains[0] == background and gains[own] == 0 and gains[competitor] == cross
        training.append(panels[0])
        tests.append(panel_for(output, background, cross, test=True))
        weights.append(gains)
        history.append(edits)

    learned = evaluate(training, tests, weights)
    assert learned["training_gaps"] == (1, 1)
    assert learned["correct_masks"] == learned["test_masks"] == 48
    assert learned["worst_test_margin"] >= F(1, 4)
    control = evaluate(training, tests, [fixed_control(panel) for panel in training])
    return {"background": background, "cross": cross, "learned": learned,
            "updates": history, "fixed_control": control}


def proxy_panel(proxy, crossed, level):
    # Keep eight observations and identical (arrival, target) counts in both arms.
    return tuple(
        Trial((x if proxy and crossed else z,), y, y + level * z)
        for y, z, x in product((0, 1), repeat=3)
    )


def proxy_control(proxy):
    levels = (F(1), 1 - STEP, 1 + STEP)
    coupled = [proxy_panel(proxy, False, level) for level in levels]
    crossed = [proxy_panel(proxy, True, level) for level in levels]
    learned, _ = calibrate(coupled, (F(0),))
    frozen = evaluate([coupled[0]], [crossed[0]], [learned])
    # One contradictory panel can veto formation without weakening an existing path.
    mixed = [coupled[0], coupled[1], crossed[2]]
    confirmed, _ = calibrate(mixed, (F(0),))
    retained, _ = calibrate(mixed, learned)
    corrected, _ = calibrate(crossed, retained)
    assert learned == (1,)
    assert frozen["correct_masks"] == (6 if proxy else 8)
    assert confirmed == ((0,) if proxy else (1,))
    assert retained == learned
    assert corrected == ((0,) if proxy else (1,))
    return {"coupled_training": frozen, "gain_with_crossed_confirmation": confirmed[0],
            "existing_after_one_crossed_panel": retained[0],
            "existing_after_three_crossed_panels": corrected[0]}


def run():
    empty = [(F(0),) * len(CANDIDATES)] * 2
    original = phase(*BASE, empty)
    swapped = phase(*reversed(BASE), original["learned"]["gains"])
    assert max(swapped["fixed_control"]["training_gaps"]) <= -F(1, 4)
    restored = phase(*BASE, swapped["learned"]["gains"])
    assert restored["learned"] == original["learned"]
    return {"candidate_order": CANDIDATES, "original": original, "swapped": swapped,
            "restored": restored, "disturbance": proxy_control(False), "proxy": proxy_control(True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = run()
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, default=float)
        stream.write("\n")


if __name__ == "__main__":
    main()
