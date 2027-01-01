"""E-28: infer external timing from a quantized, leaky trace of local spikes."""
import argparse
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

from . import delayed_sensor as e26
from . import delay_identification as e27


SCALE = 127
CENTERS = (F(0), F(3, 4), F(3, 16), F(3, 64))
RADIUS = F(169, 8128)
ALL = 0b111


def update(q, spike):
    """Round to nearest, taking exact halves away from zero."""
    numerator = 3 * SCALE * (2 * spike - 1) + q
    magnitude = (abs(numerator) + 2) // 4
    return magnitude if numerator >= 0 else -magnitude


def readback(q):
    """Decode the previous three spikes, most recent in the low bit."""
    bits = 0
    for i in range(3):
        spike = int(q > 0)
        bits |= spike << i
        q = 4 * q - 3 * SCALE * (2 * spike - 1)
    return bits


def band(moment):
    return next((d for d, center in enumerate(CENTERS) if abs(moment - center) <= RADIUS), None)


@dataclass(slots=True)
class Evidence:
    bounds: tuple[F, F] | None
    ready: int = 0
    valid: int = 0
    classes: int = 0
    possible: int = ALL
    pending: int | None = None
    confirmations: int = 0
    delay: int | None = None

    def observe(self, bits, reading):
        if self.ready < 3:
            self.ready += 1
            return None
        target = e26.reference(reading, bits & 1, self.bounds)
        if target is not None:
            self.valid += 1
            self.classes |= 1 << target
            self._record(bits, target)
        return target

    def _record(self, bits, target):
        self.possible &= bits if target else ALL ^ bits

    def _close(self, expected, moment=None):
        """Close a panel, preserving history and confirmed memory."""
        complete = self.valid == expected and self.classes == 0b11
        matches = [k for k in (1, 2, 3) if self.possible & (1 << (k - 1))]
        proposal = matches[0] if complete and len(matches) == 1 else None
        candidate = band(moment) if complete and moment is not None else None
        if moment is not None and candidate != proposal:
            proposal = None
        self._confirm(proposal)
        report = {"valid": self.valid, "complete": complete, "moment": moment,
                  "band": candidate, "matching_delays": matches, "proposal": proposal,
                  "stored_delay": self.delay}
        self.valid = self.classes = 0
        self.possible = ALL
        return report

    def _confirm(self, proposal):
        if proposal is None:
            self.pending = None
            self.confirmations = 0
        else:
            self.confirmations = self.confirmations + 1 if self.pending == proposal else 1
            self.pending = proposal
            if self.confirmations == 3:
                self.delay = proposal
                self.pending = None
                self.confirmations = 0


@dataclass(slots=True)
class TraceClock(Evidence):
    q: int = 0
    total: int = 0

    def tick(self, spike, reading):
        # A reading at t concerns the past. Add the spike at t only afterwards.
        target = self.observe(readback(self.q), reading)
        if target is not None:
            self.total += self.q * (2 * target - 1)
        self.q = update(self.q, spike)

    def finish(self, expected):
        moment = F(self.total, self.valid * SCALE) if self.valid else None
        self.total = 0
        return self._close(expected, moment)


@dataclass(slots=True)
class BitClock(Evidence):
    bits: int = 0

    def tick(self, spike, reading):
        self.observe(self.bits, reading)
        self.bits = ((self.bits << 1) | spike) & ALL

    def finish(self, expected):
        return self._close(expected)


# The cue sequence, feedback path and hidden delay belong to the simulator.
# The clock receives just one spike and one optional scalar reading per tick.
LEVELS = (F(5, 4), F(5, 4) - e26.EPS, F(5, 4) + e26.EPS)


def calibrated(channel, swapped):
    bounds = e26.coupling_bounds(e26.calibration_pairs(channel))
    panels = e26.training_panels(e26.capture(channel, swapped), bounds)
    predictor, fit = e26.learn(panels)
    assert fit["accepted"]
    return predictor, TraceClock(bounds)


def stream(predictor, channel, swapped, background, cycle, delay, *, cut=False):
    if not 1 <= delay <= e27.PREFIX:
        raise ValueError("The delay must fit the simulator's warm-up period")
    symbols = e27.with_prefix(cycle)
    previous = 0
    for t, symbol in enumerate(symbols):
        spike = predictor.predict(e26.make_cue(e26.PATTERNS[symbol], background))
        value = None
        if t >= e27.PREFIX:
            source = e26.PATTERNS[symbols[t - delay]]
            error = e26.EPS if (t + channel) % 2 else -e26.EPS
            value = e26.sensor(source, channel, swapped, previous, error, cut=cut)
        yield spike, value
        previous = spike


def measure(clock, register, predictor, channel, swapped, blocks):
    expected = 0
    for background, cycle, delay in blocks:
        expected += len(cycle)
        for spike, value in stream(predictor, channel, swapped, background, cycle, delay):
            clock.tick(spike, value)
            register.tick(spike, value)
    result = clock.finish(expected)
    direct = register.finish(expected)
    assert result["matching_delays"] == direct["matching_delays"]
    result["register_delay"] = direct["stored_delay"]
    return result


def transition(swapped):
    local = [calibrated(i, swapped) for i in (0, 1)]
    registers = [BitClock(clock.bounds) for _, clock in local]
    phases = []
    for physical in ((2, 3), (3, 1), (2, 3)):
        states, reports = [], []
        for channel, (predictor, clock) in enumerate(local):
            delay = physical[channel]
            old = e27.State(clock.delay, predictor)
            observations = []
            for level in LEVELS:
                blocks = ((b, e27.ORDER, delay) for b in (F(0), level))
                report = measure(clock, registers[channel], predictor, channel, swapped, blocks)
                assert report["proposal"] == delay
                assert report["register_delay"] == report["stored_delay"]
                observations.append(report)
            assert [r["stored_delay"] for r in observations] == [old.delay, old.delay, delay]
            # Independent E-27 replay for comparison only. No history enters the clock.
            baseline, decision = e27.identify(e27.observe(channel, delay, swapped, old), old)
            state = e27.State(clock.delay, predictor)
            assert decision["status"] == "accepted" and state == baseline
            states.append(state)
            reports.append(observations)
        result = e27.score(states, physical, swapped)
        compact = [e27.State(clock.delay, predictor)
                   for clock, (predictor, _) in zip(registers, local, strict=True)]
        register_test = e27.score(compact, physical, swapped)
        assert register_test == result
        assert result["masks"] == result["total"] == 768 and result["worst_margin"] == F(1, 4)
        phases.append({"physical": physical, "series": reports,
                       "test": result, "register_test": register_test})
    return phases


def controls():
    predictor, _ = calibrated(0, False)
    alternating = tuple(pair * 2 for pair in product(range(4), repeat=2))
    periodic = tuple(product(range(4), repeat=3))
    cases = {
        "mixed": [(e27.ORDER, d) for d in (1, 3, 3, 3, 3)],
        "period_two": [(cycle, 3) for cycle in alternating],
        "period_three": [(cycle, 4) for cycle in periodic],
        "four_ticks": [(e27.covering_cycle(4), 4)],
        "other_source": [(e27.ORDER, 2)],
        "silence_bias": [(e27.ORDER, 2), ((0,) * 64, 2)],
    }
    results = {}
    for name, sequences in cases.items():
        clock = TraceClock(e26.coupling_bounds(e26.calibration_pairs(0)))
        register = BitClock(clock.bounds)
        rows = []
        for level in LEVELS:
            blocks = ((level, cycle, delay) for cycle, delay in sequences)
            rows.append(measure(clock, register, predictor, 0, name == "other_source", blocks))
        results[name] = rows
    assert all(r["band"] == 2 and not r["matching_delays"] for r in results["mixed"])
    assert all(r["matching_delays"] == [1, 3] for r in results["period_two"])
    assert all(r["band"] == 0 for name in ("four_ticks", "other_source") for r in results[name])
    assert results["period_three"][-1]["stored_delay"] == 1
    assert results["silence_bias"][-1]["stored_delay"] is None
    assert results["silence_bias"][-1]["register_delay"] == 2
    return results


def run():
    return {"straight": transition(False), "swapped": transition(True), "controls": controls()}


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
