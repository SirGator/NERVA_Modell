"""E-31: choose an isolated impulse from disagreement among sensor forecasts."""
import argparse
from fractions import Fraction as F
from itertools import combinations, product
import json
from pathlib import Path

from . import decaying_trace as e28
from . import delayed_sensor as e26
from . import delay_consistency as e30


PORTS = ("A", "B")
TIMES = (1, 2, 3)
REST = "rest"
OFF = ("off", 0)
SITES = tuple(product(PORTS, TIMES))
ALL = (OFF, *SITES)
VISIBLE = frozenset(SITES)


def drive(candidates, action, visible=VISIBLE):
    """Each remaining observable path excites exactly one output by one unit."""
    return sum(port == action and (port, d) in visible for port, d in candidates)


def gain(candidates, action, visible=VISIBLE):
    """Diagnostic pair count. The action circuit itself only compares drives."""
    q = drive(candidates, action, visible)
    return q * (2 * len(candidates) - q - 1) // 2


def choose(candidates, visible=VISIBLE):
    # A shared ambiguity gate, unit threshold and one winner per probe.
    if len(candidates) < 2:
        return REST
    a, b = (drive(candidates, port, visible) for port in PORTS)
    if max(a, b) < 1:
        return REST
    return "A" if a >= b else "B"


def retain(candidates, action, observed):
    """Missing or ambiguous readings match either forecast."""
    valid = [(d, bit) for d, bit in zip(TIMES, observed, strict=True) if bit is not None]
    return tuple(h for h in candidates if all((h == (action, d)) == bit for d, bit in valid))


def decode(action, pairs, bounds):
    """Subtract matched quiet readings, allowing for error in both samples."""
    observed = []
    for d, (quiet, probe) in zip(TIMES, pairs, strict=True):
        delta = None if quiet is None or probe is None else probe - quiet
        echo = int(action != REST and d == 1)
        observed.append(e26.reference(delta, echo, bounds, epsilon=2 * e26.EPS))
    return tuple(observed)


def explore(read, bounds, candidates=ALL, *, visible=VISIBLE, budget=2):
    """Only the selected port reaches the environment. No truth label is provided."""
    steps = []
    while len(steps) < budget:
        action = choose(candidates, visible)
        if action == REST:
            break
        decoded = decode(action, read(action), bounds)
        response = tuple(bit if (action, d) in visible else None
                         for d, bit in zip(TIMES, decoded, strict=True))
        remaining = retain(candidates, action, response)
        steps.append({"port": action, "gain": gain(candidates, action, visible),
                      "response": response, "before": len(candidates), "after": len(remaining)})
        # An unexpected dropout makes this site unavailable for the current run.
        visible = visible.difference((action, d) for d, bit in zip(TIMES, response, strict=True)
                                     if bit is None)
        candidates = remaining
    status = "resolved" if len(candidates) == 1 else "unresolved"
    if not candidates:
        status = "conflict"
    return {"status": status, "remaining": candidates, "steps": steps}


# Simulator. A pulse at time zero enters the selected port. The hidden path
# delays that port's activity. Both ports also cause a separate one-tick echo.
BASE = (F(3, 4), F(-1, 4), F(5, 4))
NOISE = (-e26.EPS, e26.EPS) * 3


def calibration(channel):
    return e26.coupling_bounds(e26.calibration_pairs(channel))


def trial(truth, action, channel=0, noise=NOISE, *, visible=VISIBLE, drift=(0, 0, 0)):
    port, delay = truth
    selected = (int(action == port), 0, 0, 0)
    motor = (int(action != REST), 0, 0)
    pairs = []
    for t, base in zip(TIMES, BASE, strict=True):
        signal = selected[t - delay] if truth != OFF and t >= delay else 0
        echo = e26.COUPLINGS[channel] * motor[t - 1]
        quiet = base + noise[2 * t - 2]
        probe = base + drift[t - 1] + signal + echo + noise[2 * t - 1]
        measured = action == REST or (action, t) in visible
        pairs.append((quiet, probe if measured else None))
    return tuple(pairs)


def subsets(items):
    for size in range(len(items) + 1):
        yield from combinations(items, size)


def selection():
    """Check all candidate sets and visibility masks against direct pair counts."""
    checked = runs = resolved = 0
    for sites in subsets(SITES):
        visible = frozenset(sites)
        forecasts = {a: {h: tuple(int(h == (a, d)) if (a, d) in visible else None
                                  for d in TIMES) for h in ALL} for a in (REST, *PORTS)}
        for candidates in subsets(ALL):
            if not candidates:
                continue
            checked += 1
            direct = {a: sum(pred[x] != pred[y] for x, y in combinations(candidates, 2))
                      for a, pred in forecasts.items()}
            assert direct == {a: gain(candidates, a, visible) for a in forecasts}
            assert choose(candidates, visible) == max(direct, key=direct.get)
            for truth in candidates:
                remaining = candidates
                for _ in PORTS:
                    port = choose(remaining, visible)
                    if port == REST:
                        break
                    remaining = retain(remaining, port, forecasts[port][truth])
                expected = tuple(h for h in candidates if all(
                    forecasts[a][h] == forecasts[a][truth] for a in PORTS))
                assert truth in remaining and remaining == expected
                assert choose(remaining, visible) == REST
                runs += 1
                resolved += remaining == (truth,)
    return {"candidate_sets_with_masks": checked, "worlds": runs,
            "resolved": resolved, "unresolved": runs - resolved}


def analog():
    runs = correct = pulses = 0
    schedules = {"quiet": (REST, REST), **{a + b: (a, b) for a, b in product(PORTS, repeat=2)}}
    fixed = {name: 0 for name in schedules}
    examples = []
    for channel, truth in product((0, 1), ALL):
        bounds = calibration(channel)
        for noise in product((-e26.EPS, e26.EPS), repeat=6):
            def read(action):
                return trial(truth, action, channel, noise)

            result = explore(read, bounds)
            runs += 1
            correct += result["remaining"] == (truth,)
            pulses += len(result["steps"])
            if channel == 0 and noise == NOISE:
                examples.append({"truth": truth, **result})
            replies = {a: decode(a, read(a), bounds) for a in (REST, *PORTS)}
            for name, actions in schedules.items():
                remaining = ALL
                for action in actions:
                    remaining = retain(remaining, action, replies[action])
                assert truth in remaining
                fixed[name] += remaining == (truth,)
    return {"runs": runs, "correct": correct, "pulses": pulses,
            "fixed_correct": fixed, "examples": examples}


def targeted():
    """Share the two initial probes. Compare choices when the missing site reopens."""
    rows = []
    bounds = calibration(0)
    for missing in SITES:
        visible = VISIBLE.difference([missing])
        for truth in (missing, OFF):
            initial = explore(lambda a: trial(truth, a, visible=visible), bounds, visible=visible)
            candidates = initial["remaining"]
            assert candidates == (OFF, missing)
            blocked = choose(candidates, visible)
            result = explore(lambda a: trial(truth, a), bounds, candidates, budget=1)
            fixed = {a: retain(candidates, a, decode(a, trial(truth, a), bounds)) == (truth,)
                     for a in PORTS}
            rows.append({"missing": missing, "truth": truth, "initial": initial,
                         "still_blocked": blocked,
                         "active": result, "fixed_correct": fixed})
    return rows


def passive_candidates(ticks, bounds):
    """Keep the per-block uncertainty, including the possibility of no causal path."""
    clock = e30.ConsistentClock(bounds)
    for spike, value in ticks:
        clock.tick(spike, value)
    possible = clock.finish(e30.WIDTH)["possible"]
    return (OFF, *(h for h in SITES if possible & (1 << (h[1] - 1))))


def alias_replay():
    predictor, trace = e28.calibrated(0, False)
    rows = []
    for level in e28.LEVELS:
        reference = e30.alias_blocks(predictor, level, (1, 1))
        for physical, route in product(((1, 1), (3, 2)), (*PORTS, None)):
            blocks = e30.alias_blocks(predictor, level, physical)
            assert blocks == reference
            phases = []
            for block, delay in zip(blocks, physical, strict=True):
                candidates = passive_candidates(block, trace.bounds)
                truth = (route, delay) if route else OFF
                result = explore(lambda a: trial(truth, a), trace.bounds, candidates)
                phases.append({"passive": candidates, "truth": truth, **result})
            rows.append({"level": level, "physical": physical, "route": route, "phases": phases})
    return rows


def controls():
    bounds = calibration(0)
    off = trial(OFF, "A")
    echo_only = tuple(int(probe - quiet >= e26.MID) for quiet, probe in off)
    shifted = trial(OFF, "A", drift=(0, 1, 0))
    genuine = trial(("A", 2), "A")
    assert shifted == genuine
    drift = explore(lambda a: trial(OFF, a, drift=(0, 1, 0)), bounds)
    double = explore(lambda a: trial(("A", 2), a, drift=(0, 0, 1)), bounds)
    return {"without_echo_correction": retain(ALL, "A", echo_only),
            "corrected": explore(lambda a: trial(OFF, a), bounds),
            "same_readings": shifted == genuine, "drift": drift, "double": double}


def run():
    return {"selection": selection(), "analog": analog(), "targeted": targeted(),
            "alias": alias_replay(), "controls": controls()}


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
