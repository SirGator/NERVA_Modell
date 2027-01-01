"""E-26: learn to predict a later local sensor in the presence of feedback."""
import argparse
from dataclasses import asdict, dataclass
from fractions import Fraction as F
import json
from pathlib import Path

from .inhibitory_gain import Trial, calibrate, readout
from .learned_inhibition_margin import PATTERNS, TEST


EPS = F(1, 16)
MID = F(1, 2)


@dataclass(frozen=True)
class Cue:
    active: tuple[int, int, int]
    drive: F


@dataclass(frozen=True)
class Trace:
    cue: Cue
    spike: int
    later: F | None


@dataclass(frozen=True)
class Predictor:
    gains: tuple[F, ...]
    threshold: F

    def distance(self, cue):
        inhibition = sum(g * x for g, x in zip(self.gains, cue.active, strict=True))
        return cue.drive - inhibition - self.threshold

    def predict(self, cue):
        return int(self.distance(cue) >= 0)


INITIAL = Predictor((F(0),) * 3, MID)


def coupling_bounds(pairs):
    """Each pair contains a forced-off and a forced-on reading at one fixed input."""
    if len(pairs) != 2 or any(off is None or on is None for off, on in pairs):
        return None
    deltas = [on - off for off, on in pairs]
    low, high = max(deltas) - 2 * EPS, min(deltas) + 2 * EPS
    return (low, high) if low <= high else None


def reference(value, spike, bounds, *, epsilon=EPS):
    if value is None or bounds is None:
        return None
    low, high = bounds
    if value - spike * high - epsilon >= MID:
        return 1
    if value - spike * low + epsilon < MID:
        return 0
    return None


def training_panels(series, bounds, mode="corrected"):
    """Attach the local sensor observation to the saved cue only after the spike."""
    if mode not in ("corrected", "previous", "raw", "self"):
        raise ValueError(f"Unknown observation mode {mode}")
    panels = []
    for blocks in series:
        panel = []
        for block in blocks:
            previous = None
            for index, trace in enumerate(block):
                if mode == "self":
                    current = trace.spike
                elif mode == "raw":
                    current = None if trace.later is None else int(trace.later >= MID)
                else:
                    current = reference(trace.later, trace.spike, bounds)
                target = previous if mode == "previous" else current
                previous = current
                # The first cue in each block initializes the one-trial lag control.
                if index and target is not None:
                    panel.append(Trial(trace.cue.active, target, trace.cue.drive))
        panels.append(tuple(panel))
    return tuple(panels)


def learn(panels, initial=INITIAL, *, release=False):
    """A proposal can improve a negative gap without separating the classes."""
    if any({trial.target for trial in panel} != {0, 1} for panel in panels):
        return initial, {"accepted": False, "reason": "missing_class"}
    start = list(initial.gains)
    if release:
        # If x = y throughout, the observed gap increases by exactly the removed gain.
        for path, gain in enumerate(start):
            if gain > 0 and all(row.active[path] == row.target for p in panels for row in p):
                start[path] = F(0)
    gains, _ = calibrate(panels, start)
    gap, threshold = readout(panels[0], gains)
    margin = min((row.voltage(gains) - threshold) * (1 if row.target else -1)
                 for panel in panels for row in panel)
    proposal = Predictor(gains, threshold)
    return (proposal if margin > 0 else initial), {
        "accepted": margin > 0, "proposed": asdict(proposal),
        "nominal_gap": gap, "minimum_training_margin": margin,
    }


# Environment and evaluation. No routing bit or true coupling enters learn().
COUPLINGS = (F(3, 4), F(7, 8))
# Cyclic order in which every ordered pair of the four cues occurs exactly once.
ORDER = (0, 0, 1, 0, 2, 0, 3, 1, 1, 2, 1, 3, 2, 2, 3, 3)


def make_cue(bits, background, noise0=F(0), noise1=F(0)):
    drive = background + bits[0] * (1 + noise0) + bits[1] * (1 + noise1)
    return Cue((int(background != 0), *bits), drive)


def sensor(bits, channel, swapped, spike, error, *, cut=False, disconnected=False):
    source = 0 if disconnected else bits[channel ^ swapped]
    return source + (0 if cut else COUPLINGS[channel] * spike) + error


def calibration_pairs(channel, inconsistent=False):
    # Equal input bits make these forced-action pairs independent of the route.
    bias = EPS if channel == 0 else -EPS
    change = MID if inconsistent else F(0)
    return tuple(
        (sensor(bits, channel, False, 0, -bias),
         sensor(bits, channel, False, 1, bias * level) + change * level)
        for level, bits in enumerate(((0, 0), (1, 1)))
    )


def capture(channel, swapped, predictor=INITIAL, *, cut=False, disconnected=False):
    series = []
    for level in (F(5, 4), F(5, 4) - EPS, F(5, 4) + EPS):
        blocks = []
        for background in (F(0), level):
            block = []
            for index, symbol in enumerate((ORDER[-1], *ORDER)):
                bits = PATTERNS[symbol]
                cue = make_cue(bits, background)
                spike = predictor.predict(cue)
                error = EPS if (index + channel) % 2 else -EPS
                later = sensor(bits, channel, swapped, spike, error, cut=cut,
                               disconnected=disconnected)
                block.append(Trace(cue, spike, later))
            blocks.append(block)
        series.append(blocks)
    return series


def score(predictors, swapped):
    """Freeze both predictors. Deliver the later stimulus with action clamped off."""
    correct = single = 0
    distances = []
    for bits, background, noise0, noise1 in TEST:
        cue = make_cue(bits, background, noise0, noise1)
        prediction = tuple(p.predict(cue) for p in predictors)
        measured = tuple(int(sensor(bits, i, swapped, 0, error) >= MID)
                         for i, error in enumerate((-EPS, EPS)))
        correct += prediction == measured
        single += sum(bits) == 1 and prediction == measured
        distances.extend(p.distance(cue) * (1 if bit else -1)
                         for p, bit in zip(predictors, measured, strict=True))
    return {"masks": correct, "single_cue_masks": single, "worst_margin": min(distances)}


def experiments(channel, swapped):
    bounds = coupling_bounds(calibration_pairs(channel))
    invalid = coupling_bounds(calibration_pairs(channel, inconsistent=True))
    assert invalid is None
    series = capture(channel, swapped)
    panels = {mode: training_panels(series, bounds, mode)
              for mode in ("corrected", "raw", "self", "previous")}
    panels["cut"] = training_panels(capture(channel, swapped, cut=True), None, "raw")
    panels["disconnected"] = training_panels(capture(channel, swapped, disconnected=True), bounds)
    panels["invalid"] = training_panels(series, invalid)
    assert panels["corrected"] == panels["cut"]
    assert panels["raw"] == panels["self"]
    return panels


def world(swapped):
    first, second = (experiments(i, swapped) for i in (0, 1))
    results = {}
    for name in first:
        training = (first[name], second[name])
        predictors, proposals = zip(*(learn(rows) for rows in training), strict=True)
        references = [row.target for panels in training for panel in panels for row in panel]
        results[name] = {
            "references": len(references), "positives": sum(references),
            "proposals": proposals, "deployed": [asdict(p) for p in predictors],
            "test": score(predictors, swapped), "other_route": score(predictors, not swapped),
        }
    learned = results["corrected"]
    assert learned == results["cut"] and learned["references"] == 192
    assert learned["test"] == {"masks": 48, "single_cue_masks": 24, "worst_margin": F(1, 4)}
    assert learned["other_route"]["masks"] == 24
    assert results["raw"] == results["self"] and results["raw"]["test"]["single_cue_masks"] == 0
    assert results["disconnected"]["positives"] == results["invalid"]["references"] == 0
    for name in ("previous", "disconnected", "invalid"):
        assert not any(proposal["accepted"] for proposal in results[name]["proposals"])
    for arm in results.values():
        assert arm["test"]["masks"] + arm["other_route"]["masks"] <= 6 * len(TEST) // 4
    return results


def reversal():
    original, control, switched, restored = [], [], [], []
    for channel in (0, 1):
        bounds = coupling_bounds(calibration_pairs(channel))
        first, _ = learn(training_panels(capture(channel, False), bounds))
        original.append(first)
        # Both algorithms see exactly the same return from the old predictor.
        changed = training_panels(capture(channel, True, first), bounds)
        unchanged = training_panels(capture(channel, False, first), bounds)
        silent = training_panels(capture(channel, True, first, disconnected=True), bounds)
        mixed = (unchanged[0], unchanged[1], changed[2])
        assert learn(mixed, first, release=True)[0] == first
        assert learn(silent, first, release=True)[0] == first
        control.append(learn(changed, first)[0])
        updated, _ = learn(changed, first, release=True)
        switched.append(updated)
        back = training_panels(capture(channel, False, updated), bounds)
        restored.append(learn(back, updated, release=True)[0])
    assert control == restored == original
    assert score(control, True)["masks"] == 24
    assert score(switched, True)["masks"] == score(restored, False)["masks"] == 48
    return {
        "four_group_only": score(control, True),
        "with_release": score(switched, True),
        "after_return": score(restored, False),
        "switched": [asdict(p) for p in switched],
        "restored": [asdict(p) for p in restored],
    }


def run():
    return {
        "test_masks_per_world": len(TEST), "single_cue_masks": len(TEST) // 2,
        "coupling_intervals": [coupling_bounds(calibration_pairs(i)) for i in (0, 1)],
        "straight": world(False), "swapped": world(True), "reversal": reversal(),
    }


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
