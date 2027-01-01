"""E-30: check temporal consistency before consolidating a sensor delay."""
import argparse
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import permutations, product
import json
from pathlib import Path

from . import decaying_trace as e28
from . import delay_identification as e27
from . import delay_tolerance as e29


WIDTH = len(e27.ORDER)
REQUIRED = tuple(sum(1 << p for p, pair in enumerate(e29.PAIRS) if i in pair)
                 for i in range(3))


@dataclass(slots=True)
class ConsistentClock(e29.TolerantClock):
    """Keep candidates surviving every block and strict evidence for each pair."""
    separated: int = 0

    def end_block(self):
        for p, (i, j) in enumerate(e29.PAIRS):
            distance = self.distances[p]
            for candidate in (i, j):
                cost = 2 * self.losses[candidate]
                if cost > distance:
                    self.possible &= ~(1 << candidate)
                elif cost < distance:
                    # The other endpoint cannot survive this pair in this block.
                    self.separated |= 1 << p
        self.losses = [0] * 3
        self.distances = [0] * 3

    def finish(self, expected):
        self.end_block()
        candidates = [i + 1 for i, mask in enumerate(REQUIRED)
                      if self.possible & (1 << i) and self.separated & mask == mask]
        proposal = candidates[0] if self.classes == 0b11 and len(candidates) == 1 else None
        self._confirm(proposal)
        report = {"valid": self.valid, "missing": expected - self.valid,
                  "possible": self.possible, "separated": self.separated,
                  "proposal": proposal, "stored_delay": self.delay}
        self.possible = e28.ALL
        self.separated = self.valid = self.classes = 0
        return report


# The simulator supplies fixed boundaries. Neither clock receives the source
# delay, the occurrence of injected errors, or a full list of observations.
def measure(clock, pooled, blocks, expected):
    counts = []
    for index, block in enumerate(blocks):
        if index:
            clock.end_block()
        for spike, value in block:
            clock.tick(spike, value)
            pooled.tick(spike, value)
        counts.append({"losses": clock.losses.copy(), "distances": clock.distances.copy()})
    result = clock.finish(expected)
    result["blocks"] = counts
    result["pooled"] = pooled.finish(expected)
    assert result["proposal"] in (None, result["pooled"]["proposal"])
    return result


def clocks(bounds):
    return ConsistentClock(bounds), e29.TolerantClock(bounds)


def repeated(bounds, panels, expected):
    local, pooled = clocks(bounds)
    return [measure(local, pooled, blocks, expected) for blocks in panels]


def redistribution():
    """Keep each damaged phase and its history, only changing the affected cycle."""
    predictor, trace = e28.calibrated(0, False)
    switched, burst, spread = [], [], []
    for level in e28.LEVELS:
        first = e29.panel(predictor, 0, False, 1, 3, (level,))
        stable = e29.panel(predictor, 0, False, 3, 1, (level,))
        damaged = stable.damaged(32, 0)
        switched.append([first.ticks] + [stable.ticks] * 4)
        burst.append([tuple(damaged)] + [stable.ticks] * 4)
        blocks = [list(stable.ticks) for _ in range(5)]
        for rank, (index, _) in enumerate(stable.differences):
            blocks[rank % 5][index] = damaged[index]
        spread.append(blocks)
    assert switched == burst
    return {"identical_ticks": switched == burst,
            "switch": repeated(trace.bounds, switched, 5 * WIDTH),
            "burst": repeated(trace.bounds, burst, 5 * WIDTH),
            "spread": repeated(trace.bounds, spread, 5 * WIDTH)}


def allocations():
    """Exhaust all counts of targeted substitutions in two 64-tick blocks."""
    predictor, trace = e28.calibrated(0, False)
    rows = []
    for delay, rival in permutations(e29.DELAYS, 2):
        left, right = [e29.panel(predictor, 0, False, delay, rival, (level,))
                       for level in (F(0), e28.LEVELS[0])]
        size = len(left.differences)
        assert size == len(right.differences) == 32
        variants = [[panel.damaged(f, 0) for f in range(size + 1)] for panel in (left, right)]
        outcomes = (delay, None, rival)
        # Rows: pooled decision. Columns: block decision. In both axes use
        # the order true delay, undecided, rival.
        table = [[0] * 3 for _ in outcomes]
        for a, b in product(range(size + 1), repeat=2):
            blocks = (variants[0][a], variants[1][b])
            row = measure(*clocks(trace.bounds), blocks, 2 * WIDTH)
            pooled, local = row["pooled"]["proposal"], row["proposal"]
            table[outcomes.index(pooled)][outcomes.index(local)] += 1
            assert pooled == (delay if a + b < size else rival if a + b > size else None)
            assert local == (pooled if (2 * a - size) * (2 * b - size) >= 0 else None)
        rows.append({"delay": delay, "rival": rival, "pooled_by_local": table})
    return rows


def transition(swapped):
    local = [e28.calibrated(i, swapped) for i in (0, 1)]
    pairs = [clocks(trace.bounds) for _, trace in local]
    phases = []
    for physical, errors, missing in (((2, 3), 31, 0), ((3, 1), 24, 15), ((2, 3), 0, 63)):
        states, controls, reports = [], [], []
        for channel, (predictor, _) in enumerate(local):
            clock, pooled = pairs[channel]
            delay, rival = physical[channel], pooled.delay or 1
            series = []
            for level in e28.LEVELS:
                # Damage the whole panel *before* splitting it, exactly as in E-29.
                source = e29.panel(predictor, channel, swapped, delay, rival, (F(0), level))
                ticks = source.damaged(errors, missing)
                cut = e27.PREFIX + WIDTH
                series.append(measure(clock, pooled, (ticks[:cut], ticks[cut:]), source.expected))
            states.append(e27.State(clock.delay, predictor))
            controls.append(e27.State(pooled.delay, predictor))
            reports.append(series)
        test = e27.score(states, physical, swapped) if all(s.delay is not None for s in states) else None
        phases.append({"physical": physical, "errors": errors, "missing": missing,
                       "series": reports, "test": test,
                       "pooled_test": e27.score(controls, physical, swapped)})
    return phases


def split_budget():
    """Diagnostic after the failed switch. Hold totals at 24 errors and 15 gaps."""
    predictor, trace = e28.calibrated(0, False)
    rows = []
    for delay, rival in permutations(e29.DELAYS, 2):
        left, right = [e29.panel(predictor, 0, False, delay, rival, (level,))
                       for level in (F(0), e28.LEVELS[0])]
        tested = pooled_correct = 0
        accepted = []
        for f, m in product(range(25), range(16)):
            if f + m > len(left.differences) or (24 - f) + (15 - m) > len(right.differences):
                continue
            blocks = (left.damaged(f, m), right.damaged(24 - f, 15 - m))
            row = measure(*clocks(trace.bounds), blocks, 2 * WIDTH)
            tested += 1
            pooled_correct += row["pooled"]["proposal"] == delay
            assert row["proposal"] == (delay if 2 * f + m in (31, 32) else None)
            if row["proposal"] == delay:
                accepted.append([f, m])
        rows.append({"delay": delay, "rival": rival, "tested": tested,
                     "pooled_correct": pooled_correct, "accepted_first_block": accepted})
    return rows


def recovery():
    predictor, trace = e28.calibrated(0, False)
    a, b = [e29.panel(predictor, 0, False, k, j, (e28.LEVELS[0],)).ticks
            for k, j in ((1, 3), (3, 1))]
    # Acquire 1 from scratch, begin learning 3, interrupt, then learn 3 again.
    panels = [[a] * 5] * 3 + [[b] * 5] * 2 + [[a] + [b] * 4] + [[b] * 5] * 3
    return repeated(trace.bounds, panels, 5 * WIDTH)


def partition(ticks, phase):
    """Keep the one initial warm-up and all partial blocks at both ends."""
    cuts = [0, *range(e27.PREFIX + (phase or WIDTH), len(ticks), WIDTH), len(ticks)]
    return [ticks[a:b] for a, b in zip(cuts[:-1], cuts[1:], strict=True)]


def shifts():
    predictor, trace = e28.calibrated(0, False)
    streams = {d: list(e28.stream(predictor, 0, False, e28.LEVELS[0], e27.ORDER * 5, d))
               for d in e29.DELAYS}
    rows = []
    for delay, rival in permutations(e29.DELAYS, 2):
        fixed, shifted = [], []
        for offset in range(WIDTH):
            start = e27.PREFIX + WIDTH + offset
            stop = start + WIDTH
            ticks = streams[delay].copy()
            ticks[start:stop] = streams[rival][start:stop]
            for phase, accepted in ((0, fixed), (WIDTH // 2, shifted)):
                blocks = partition(ticks, phase)
                report = measure(*clocks(trace.bounds), blocks, 5 * WIDTH)
                assert report["pooled"]["proposal"] == delay
                assert report["pooled"]["losses"][delay - 1] == 32
                errors = [b["losses"][delay - 1] for b in report["blocks"]]
                assert report["proposal"] == (delay if max(errors) == 16 else None)
                if report["proposal"] is not None:
                    accepted.append(offset)
        rows.append({"delay": delay, "rival": rival, "missed": fixed,
                     "missed_shifted": shifted, "missed_both": sorted(set(fixed) & set(shifted))})
    return rows


def alias_blocks(predictor, level, physical):
    """Withhold readings in the second block when the last two spikes differ."""
    first = list(e28.stream(predictor, 0, False, level, (0, 3) * 32, physical[0]))
    second = list(e28.stream(predictor, 0, False, level, (0, 0, 3, 3) * 16, physical[1]))
    for t in range(e27.PREFIX, len(second)):
        if second[t - 1][0] != second[t - 2][0]:
            second[t] = (second[t][0], None)
    return first, second


def alias():
    predictor, trace = e28.calibrated(0, False)
    fixed, changed, damaged = [], [], []
    for level in e28.LEVELS:
        first, second = alias_blocks(predictor, level, (1, 1))
        fixed.append((first, second))
        changed.append(alias_blocks(predictor, level, (3, 2)))
        broken = first.copy()
        spike, value = broken[e27.PREFIX]
        broken[e27.PREFIX] = (spike, value + 1 - 2 * first[e27.PREFIX - 1][0])
        damaged.append((broken, second))
    assert fixed == changed
    return {"identical_ticks": fixed == changed,
            "fixed": repeated(trace.bounds, fixed, 2 * WIDTH),
            "changed": repeated(trace.bounds, changed, 2 * WIDTH),
            "one_error": repeated(trace.bounds, damaged, 2 * WIDTH)}


def run():
    return {"redistribution": redistribution(), "allocations": allocations(),
            "straight": transition(False), "swapped": transition(True),
            "recovery": recovery(), "shifts": shifts(), "alias": alias(),
            "split_budget": split_budget()}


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
