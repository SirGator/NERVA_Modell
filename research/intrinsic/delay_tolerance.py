"""E-29: local delay inference with missing and corrupted sensor readings."""
import argparse
from dataclasses import dataclass, field
from fractions import Fraction as F
from itertools import permutations
import json
from pathlib import Path

from . import decaying_trace as e28
from . import delay_identification as e27


DELAYS = (1, 2, 3)
PAIRS = ((0, 1), (0, 2), (1, 2))


@dataclass(slots=True)
class TolerantClock(e28.BitClock):
    """Keep the E-28 shift register, sensor correction and confirmation rule."""
    losses: list[int] = field(default_factory=lambda: [0] * 3)
    distances: list[int] = field(default_factory=lambda: [0] * 3)

    def _record(self, bits, target):
        forecasts = (bits & 1, (bits >> 1) & 1, (bits >> 2) & 1)
        for i, prediction in enumerate(forecasts):
            self.losses[i] += prediction != target
        for p, (i, j) in enumerate(PAIRS):
            self.distances[p] += forecasts[i] != forecasts[j]

    def finish(self, expected):
        # The panel size is only used for reporting. No estimated error rate.
        d12, d13, d23 = self.distances
        nearest = (min(d12, d13), min(d12, d23), min(d13, d23))
        margins = [d - 2 * loss for d, loss in zip(nearest, self.losses, strict=True)]
        candidates = [i for i, margin in enumerate(margins, 1) if margin > 0]
        proposal = candidates[0] if self.classes == 0b11 and len(candidates) == 1 else None
        self._confirm(proposal)
        report = {"valid": self.valid, "missing": expected - self.valid,
                  "losses": self.losses, "distances": self.distances, "margins": margins,
                  "proposal": proposal, "stored_delay": self.delay}
        self.valid = self.classes = 0
        self.losses = [0] * 3
        self.distances = [0] * 3
        return report


# Only the simulator knows the true and rival delays or the injected faults.
@dataclass(frozen=True)
class Panel:
    ticks: tuple[tuple[int, F | None], ...]
    differences: tuple[tuple[int, int], ...]
    unanimous: tuple[tuple[int, int], ...]
    expected: int

    def damaged(self, errors, missing, *, erase_unanimous=False):
        flips = self.differences[:errors]
        pool = self.unanimous if erase_unanimous else self.differences[errors:]
        gaps = pool[:missing]
        if len(flips) != errors or len(gaps) != missing:
            raise ValueError("Too few eligible samples for the requested faults")
        ticks = list(self.ticks)
        for index, truth in flips:
            spike, value = ticks[index]
            ticks[index] = (spike, value + 1 - 2 * truth)
        for index, _ in gaps:
            ticks[index] = (ticks[index][0], None)
        return ticks


def panel(predictor, channel, swapped, delay, rival, backgrounds):
    ticks, differences, unanimous = [], [], []
    for level in backgrounds:
        history = []
        for spike, value in e28.stream(predictor, channel, swapped, level, e27.ORDER, delay):
            if value is not None:
                truth = history[-delay]
                if truth != history[-rival]:
                    differences.append((len(ticks), truth))
                elif len(set(history[-3:])) == 1:
                    unanimous.append((len(ticks), truth))
            ticks.append((spike, value))
            history.append(spike)
    # Flip 1 → 0 first. Half the disagreements yield the AND of the two lags.
    differences.sort(key=lambda pair: -pair[1])
    expected = len(backgrounds) * len(e27.ORDER)
    return Panel(tuple(ticks), tuple(differences), tuple(unanimous), expected)


def measure(clock, ticks, expected, strict=None):
    for spike, value in ticks:
        clock.tick(spike, value)
        if strict is not None:
            strict.tick(spike, value)
    report = clock.finish(expected)
    if strict is not None:
        report["strict"] = strict.finish(expected)
    return report


def budgets():
    """One targeted placement per ordered pair and integer budget up to equality."""
    predictor, trace = e28.calibrated(0, False)
    rows = []
    for delay, rival in permutations(DELAYS, 2):
        source = panel(predictor, 0, False, delay, rival, (F(0), e28.LEVELS[0]))
        distance = len(source.differences)
        assert distance == 64
        correct = ties = 0
        for errors in range(distance // 2 + 1):
            for missing in range(distance - 2 * errors + 1):
                ticks = source.damaged(errors, missing)
                result = measure(TolerantClock(trace.bounds), ticks, source.expected)
                assert result["missing"] == missing
                first, second = result["losses"][delay - 1], result["losses"][rival - 1]
                assert (first, second) == (errors, distance - missing - errors)
                if 2 * errors + missing < distance:
                    correct += result["proposal"] == delay
                else:
                    ties += first == second and result["proposal"] is None
        rows.append({"delay": delay, "rival": rival, "correct": correct, "ties": ties})
    return rows


def boundary():
    predictor, trace = e28.calibrated(0, False)
    results = []
    for errors, missing, unanimous in ((31, 0, False), (32, 0, False), (33, 0, False),
                                       (31, 1, False), (31, 2, False), (31, 2, True),
                                       (0, 64, False)):
        clock = TolerantClock(trace.bounds)
        series = []
        for level in e28.LEVELS:
            source = panel(predictor, 0, False, 3, 1, (F(0), level))
            ticks = source.damaged(errors, missing, erase_unanimous=unanimous)
            series.append(measure(clock, ticks, source.expected))
        results.append({"errors": errors, "missing": missing,
                        "erase_unanimous": unanimous, "series": series})
    return results


def transition(swapped):
    local = [e28.calibrated(i, swapped) for i in (0, 1)]
    clocks = [TolerantClock(trace.bounds) for _, trace in local]
    strict = [e28.BitClock(trace.bounds) for _, trace in local]
    phases = []
    for physical, errors, missing in (((2, 3), 31, 0), ((3, 1), 24, 15), ((2, 3), 0, 63)):
        states, reports = [], []
        for channel, (predictor, _) in enumerate(local):
            clock = clocks[channel]
            old = clock.delay
            delay = physical[channel]
            rival = old if old is not None else 1
            series = []
            for level in e28.LEVELS:
                source = panel(predictor, channel, swapped, delay, rival, (F(0), level))
                ticks = source.damaged(errors, missing)
                report = measure(clock, ticks, source.expected, strict[channel])
                assert report["proposal"] == delay and report["strict"]["proposal"] is None
                assert report["losses"][delay - 1] == errors and report["missing"] == missing
                series.append(report)
            assert [r["stored_delay"] for r in series] == [old, old, delay]
            states.append(e27.State(clock.delay, predictor))
            reports.append(series)
        test = e27.score(states, physical, swapped)
        assert test["masks"] == test["total"] == 768
        phases.append({"physical": physical, "errors": errors, "missing": missing,
                       "series": reports, "test": test})
    return phases


def stationarity():
    """An actual change and a burst of errors can produce identical observations."""
    predictor, trace = e28.calibrated(0, False)
    switching = TolerantClock(trace.bounds)
    fixed = TolerantClock(trace.bounds)
    rows = []
    for level in e28.LEVELS:
        first = panel(predictor, 0, False, 1, 3, (level,))
        stable = panel(predictor, 0, False, 3, 1, (level,))
        tail = list(stable.ticks) * 4
        changed = list(first.ticks) + tail
        damaged = stable.damaged(32, 0) + tail
        assert changed == damaged
        left = measure(switching, changed, 5 * stable.expected)
        right = measure(fixed, damaged, 5 * stable.expected)
        assert left == right and left["proposal"] == 3
        rows.append({"identical_ticks": changed == damaged, "switch": left, "fixed": right})
    return rows


def run():
    return {"budgets": budgets(), "boundary": boundary(), "straight": transition(False),
            "swapped": transition(True), "stationarity": stationarity()}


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
