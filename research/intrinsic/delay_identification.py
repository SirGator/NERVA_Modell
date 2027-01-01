"""E-27: identify an external delay from one common, feedback-corrected tape."""
import argparse
from dataclasses import asdict, dataclass
from fractions import Fraction as F
from itertools import chain, product
import json
from pathlib import Path

from . import delayed_sensor as e26
from .inhibitory_gain import Trial


DELAYS = (1, 2, 3)


@dataclass(frozen=True)
class Sample:
    history: tuple[e26.Cue, ...]  # most recent first, excludes the current input
    previous_spike: int
    reading: F | None


@dataclass(frozen=True)
class State:
    delay: int | None = None
    predictor: e26.Predictor = e26.INITIAL


def observations(series, bounds, *, raw=False):
    """Keep the same sensor ticks and use action at t-1 for every candidate."""
    panels = []
    for block in series:
        rows = []
        for sample in block:
            if sample.reading is None:
                continue
            target = (int(sample.reading >= e26.MID) if raw else
                      e26.reference(sample.reading, sample.previous_spike, bounds))
            if target is not None:
                rows.append((sample.history, target))
        panels.append(rows)
    return panels


def conflicts(rows, delay):
    """Count complete early patterns with both positive and negative outcomes."""
    outcomes = {}
    for history, target in rows:
        cue = history[delay - 1]
        outcomes.setdefault(cue, set()).add(target)
    return sum(len(values) == 2 for values in outcomes.values())


def identify(panels, old=State(), delays=DELAYS):
    """Return persistent memory and the decision for this block separately."""
    if len(panels) != 3 or not delays or min(delays) < 1:
        raise ValueError("Expected three series and positive candidate delays")
    if any(len(history) < max(delays) for panel in panels for history, _ in panel):
        raise ValueError("All candidates require a complete shared history")
    report = {"valid": [len(panel) for panel in panels]}
    if any({target for _, target in panel} != {0, 1} for panel in panels):
        return old, {**report, "status": "missing_class"}
    counts = {d: [conflicts(panel, d) for panel in panels] for d in delays}
    viable = [d for d in delays if not conflicts(chain.from_iterable(panels), d)]
    report.update(conflicts=counts, consistent=viable)
    if len(viable) != 1:
        return old, {**report, "status": "ambiguous" if viable else "no_match"}
    chosen = viable[0]
    if any(not all(values) for d, values in counts.items() if d != chosen):
        return old, {**report, "status": "unconfirmed"}

    training = []
    for panel in panels:
        pairs = ((history[chosen - 1], target) for history, target in panel)
        training.append([Trial(cue.active, target, cue.drive) for cue, target in pairs])
    predictor, fit = e26.learn(training, old.predictor, release=True)
    if not fit["accepted"]:
        return old, {**report, "status": "no_margin"}
    return State(chosen, predictor), {**report, "status": "accepted"}


# The simulator knows the source route and physical delays. The learner only
# receives the recent cue history, its previous spike and the local reading.
PREFIX = 4


def covering_cycle(width):
    """Append the largest symbol that visits an unused window."""
    symbols = [0] * width
    seen = {tuple(symbols)}
    for _ in range(4 ** width - 1):
        tail = tuple(symbols[-(width - 1):])
        digit = next(x for x in (3, 2, 1, 0) if (*tail, x) not in seen)
        seen.add((*tail, digit))
        symbols.append(digit)
    return tuple(symbols[:4 ** width])


ORDER = covering_cycle(3)


def with_prefix(cycle):
    # Present the prefix explicitly. Each cycle starts an independent block.
    return (cycle * PREFIX)[-PREFIX:] + cycle


def capture(channel, delay, swapped, state=State(), cycles=(ORDER,), *, cut=False,
            disconnected=False):
    if not 1 <= delay <= PREFIX:
        raise ValueError("Delay exceeds the recorded history")
    series = []
    for level in (F(5, 4), F(5, 4) - e26.EPS, F(5, 4) + e26.EPS):
        rows = []
        for background, cycle in product((F(0), level), cycles):
            bits = [e26.PATTERNS[x] for x in with_prefix(cycle)]
            cues = [e26.make_cue(x, background) for x in bits]
            spikes = [state.predictor.predict(cue) for cue in cues]
            for t in range(PREFIX, len(cues)):
                error = e26.EPS if (t + channel) % 2 else -e26.EPS
                value = e26.sensor(bits[t - delay], channel, swapped, spikes[t - 1], error,
                                   cut=cut, disconnected=disconnected)
                rows.append(Sample(tuple(reversed(cues[t - PREFIX:t])), spikes[t - 1], value))
        series.append(rows)
    return series


def observe(channel, *args, **kwargs):
    bounds = e26.coupling_bounds(e26.calibration_pairs(channel))
    return observations(capture(channel, *args, **kwargs), bounds)


def score(states, physical, swapped):
    """Queue each forecast before the sensor reading it predicts is available."""
    if any(state.delay is None or not 1 <= state.delay <= PREFIX for state in states):
        raise ValueError("Scoring requires a forecast delay within the available history")
    clocks = with_prefix(ORDER[::-1])
    noise = (-e26.EPS, e26.EPS)
    correct = total = 0
    bits_correct = [0, 0]
    worst = None
    for background, n0, n1 in product((F(0), F(9, 8), F(11, 8)), noise, noise):
        pending = [{}, {}]
        for t, symbol in enumerate(clocks):
            cue = e26.make_cue(e26.PATTERNS[symbol], background, n0, n1)
            for i, state in enumerate(states):
                pending[i][t + state.delay] = state.predictor.distance(cue)
            if t < PREFIX:
                continue
            matches = []
            for i, delay in enumerate(physical):
                distance = pending[i].pop(t)
                source = e26.PATTERNS[clocks[t - delay]]
                actual = e26.sensor(source, i, swapped, 0, noise[i]) >= e26.MID
                matches.append((distance >= 0) == actual)
                bits_correct[i] += matches[-1]
                margin = distance if actual else -distance
                worst = margin if worst is None else min(worst, margin)
            correct += all(matches)
            total += 1
    return {"masks": correct, "total": total, "per_sensor": bits_correct, "worst_margin": worst}


def transition(swapped):
    states = (State(), State())
    phases = []
    for physical in ((2, 3), (3, 1), (2, 3)):
        updated, reports = [], []
        for i, delay in enumerate(physical):
            old = states[i]
            panels = observe(i, delay, swapped, old)
            cut = capture(i, delay, swapped, old, cut=True)
            assert panels == observations(cut, None, raw=True)
            if old.delay is not None:
                previous = observe(i, old.delay, swapped, old)
                mixed = (previous[0], previous[1], panels[2])
                assert identify(mixed, old)[0] == old
                assert identify(([], [], []), old)[0] == old
            state, report = identify(panels, old)
            assert report["status"] == "accepted" and state.delay == delay
            updated.append(state)
            reports.append(report)
        states = tuple(updated)
        test = score(states, physical, swapped)
        fixed = score([State(1, s.predictor) for s in states], physical, swapped)
        assert test["masks"] == test["total"] == 768 and test["worst_margin"] == F(1, 4)
        assert fixed["masks"] == (192 if physical == (2, 3) else 384)
        phases.append({"physical": physical, "learned": [asdict(s) for s in states],
                       "evidence": reports, "test": test, "fixed_one": fixed})
    assert phases[0]["learned"] == phases[2]["learned"]
    return phases


def ambiguous_timing():
    alternating = tuple(pair * 2 for pair in product(range(4), repeat=2))
    one = capture(0, 1, False, cycles=alternating)
    three = capture(0, 3, False, cycles=alternating)
    assert one == three
    bounds = e26.coupling_bounds(e26.calibration_pairs(0))
    panels = observations(one, bounds)
    empty, report = identify(panels)
    assert empty == State() and report["consistent"] == [1, 3]
    prior, _ = identify(observe(0, 2, False))
    ambiguous = observe(0, 3, False, prior, alternating)
    held, decision = identify(ambiguous, prior)
    resolved, _ = identify(observe(0, 3, False, held), held)
    assert held == prior and decision["status"] == "ambiguous" and resolved.delay == 3
    return {"period_two": report, "from_empty": empty.delay, "prior": prior.delay,
            "retained": held.delay, "after_varied_input": resolved.delay}


def horizon_control():
    periodic = observe(0, 4, False, cycles=tuple(product(range(4), repeat=3)))
    varied = observe(0, 4, False, cycles=(covering_cycle(4),))
    extended = (*DELAYS, 4)
    false_match, short = identify(periodic)
    uncertain, long = identify(periodic, delays=extended)
    rejected, excluded = identify(varied)
    found, recovered = identify(varied, delays=extended)
    assert false_match.delay == 1 and uncertain.delay is None and long["consistent"] == [1, 4]
    assert rejected.delay is None and excluded["status"] == "no_match" and found.delay == 4
    return {"physical": 4, "period_three": {"short": short, "extended": long},
            "all_histories": {"short": excluded, "extended": recovered}}


def feedback_control():
    tape = capture(0, 2, False, disconnected=True)
    bounds = e26.coupling_bounds(e26.calibration_pairs(0))
    raw, uncorrected = identify(observations(tape, None, raw=True))
    corrected, adjusted = identify(observations(tape, bounds))
    assert raw.delay == 1 and corrected == State() and adjusted["status"] == "missing_class"
    return {"raw": uncorrected, "corrected": adjusted}


def run():
    return {"straight": transition(False), "swapped": transition(True),
            "ambiguous": ambiguous_timing(), "horizon": horizon_control(),
            "feedback_only": feedback_control()}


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
