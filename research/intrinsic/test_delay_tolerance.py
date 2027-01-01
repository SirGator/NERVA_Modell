"""E-29: check the streaming rule against complete histories and boundary cases."""
from collections import Counter
from fractions import Fraction as F
from itertools import permutations
import unittest

from . import decaying_trace as e28
from . import delayed_sensor as e26
from . import delay_tolerance as model


class DelayTolerance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.predictor, trace = e28.calibrated(0, False)
        cls.bounds = trace.bounds
        cls.source = model.panel(cls.predictor, 0, False, 3, 1, (F(0), e28.LEVELS[0]))

    def test_histories_match_balanced_lean_panel(self):
        for swapped in (False, True):
            for channel in (0, 1):
                predictor, trace = e28.calibrated(channel, swapped)
                for level in e28.LEVELS:
                    for delay, rival in permutations(model.DELAYS, 2):
                        source = model.panel(predictor, channel, swapped, delay, rival, (F(0), level))
                        history, counts = [], Counter()
                        for spike, value in source.ticks:
                            if value is not None:
                                counts[tuple(history[-3:])] += 1
                                self.assertEqual(e26.reference(value, history[-1], trace.bounds),
                                                 history[-delay])
                            history.append(spike)
                        self.assertEqual(len(counts), 8)
                        self.assertEqual(set(counts.values()), {16})

    def test_streaming_counts_and_gaps_against_full_history(self):
        clock = model.TolerantClock(self.bounds)
        history, losses, distances = [], [0] * 3, [0] * 3
        valid = 0
        for spike, value in self.source.damaged(24, 15):
            if history:
                target = e26.reference(value, history[-1], self.bounds)
                if target is not None:
                    valid += 1
                    for i in range(3):
                        losses[i] += history[-1 - i] != target
                    for p, (a, b) in enumerate(((1, 2), (1, 3), (2, 3))):
                        distances[p] += history[-a] != history[-b]
            clock.tick(spike, value)
            history.append(spike)
            self.assertEqual(clock.bits, sum(x << i for i, x in enumerate(history[:-4:-1])))
            self.assertEqual((clock.valid, clock.losses, clock.distances), (valid, losses, distances))
        report = clock.finish(128)
        self.assertEqual((report["valid"], report["missing"], report["proposal"]), (113, 15, 3))
        self.assertEqual(clock.losses + clock.distances, [0] * 6)

    def test_every_integer_budget_and_pair(self):
        rows = model.budgets()
        self.assertEqual({(r["delay"], r["rival"]) for r in rows}, set(permutations((1, 2, 3), 2)))
        self.assertEqual([(r["correct"], r["ties"]) for r in rows], [(1056, 33)] * 6)

    def test_boundary_and_false_confirmation(self):
        rows = model.boundary()
        final = [r["series"][-1] for r in rows]
        self.assertEqual([r["stored_delay"] for r in final], [3, None, 1, 3, None, 3, None])
        self.assertEqual([r["distances"][1] for r in final], [64, 64, 64, 63, 62, 64, 0])
        self.assertEqual(final[1]["losses"], [32, 64, 32])
        self.assertEqual(final[2]["losses"], [31, 65, 33])
        self.assertEqual(final[-1]["losses"], [0, 32, 0])
        reverse = model.panel(self.predictor, 0, False, 1, 3, (F(0), e28.LEVELS[0]))
        for errors, missing in ((32, 0), (0, 64)):
            self.assertEqual(self.source.damaged(errors, missing), reverse.damaged(errors, missing))

    def test_ambiguity_interrupts_confirmation_without_erasing_knowledge(self):
        clock = model.TolerantClock(self.bounds, delay=1)
        for i, errors in enumerate((31, 31, 32, 31, 31, 31)):
            report = model.measure(clock, self.source.damaged(errors, 0), 128)
            self.assertEqual(report["stored_delay"], 1 if i < 5 else 3)
            self.assertEqual(clock.confirmations, (i + 1) % 3)
            if i == 2:
                self.assertIsNone(clock.pending)
                self.assertIsNone(report["proposal"])

    def test_unique_minimum_can_fail_the_sufficient_condition(self):
        ticks = list(self.source.ticks)
        for index, truth in self.source.unanimous:
            spike, value = ticks[index]
            ticks[index] = (spike, value + 1 - 2 * truth)
        report = model.measure(model.TolerantClock(self.bounds), ticks, 128)
        self.assertEqual(report["losses"], [96, 96, 32])
        self.assertIsNone(report["proposal"])

    def test_one_class_or_uncertain_sensor_is_insufficient(self):
        for value in (F(0), F(1, 2), None):
            clock = model.TolerantClock((F(0), F(0)))
            for spike in (1, 1, 0):
                clock.tick(spike, None)
            clock.tick(1, value)
            report = clock.finish(1)
            self.assertEqual(report["valid"], int(value == 0))
            if value == 0:
                self.assertGreater(report["margins"][0], 0)
            self.assertIsNone(report["proposal"])

    def test_extra_silence_preserves_differences(self):
        silence = list(e28.stream(self.predictor, 0, False, F(0), (0,) * 256, 3))
        ticks = self.source.damaged(31, 1)
        first = model.measure(model.TolerantClock(self.bounds), ticks, 128)
        second = model.measure(model.TolerantClock(self.bounds), ticks + silence, 384)
        self.assertEqual(second["valid"], first["valid"] + 256)
        for key in ("losses", "distances", "proposal"):
            self.assertEqual(first[key], second[key])

    def test_repeated_period_cannot_separate_delays_one_and_three(self):
        ticks = e28.stream(self.predictor, 0, False, F(0), (0, 3) * 32, 3)
        report = model.measure(model.TolerantClock(self.bounds), ticks, 64)
        self.assertEqual(report["losses"], [0, 64, 0])
        self.assertEqual(report["distances"], [64, 0, 64])
        self.assertIsNone(report["proposal"])

    def test_shorter_series_uses_its_own_distance(self):
        source = model.panel(self.predictor, 0, False, 3, 1, (F(0),))
        for errors, expected in ((15, 3), (16, None), (17, 1)):
            report = model.measure(model.TolerantClock(self.bounds), source.damaged(errors, 0), 64)
            self.assertEqual(report["distances"], [32] * 3)
            self.assertEqual(report["proposal"], expected)

    def test_stationarity_is_not_identifiable(self):
        rows = model.stationarity()
        for row in rows:
            self.assertTrue(row["identical_ticks"])
            self.assertEqual(row["switch"], row["fixed"])
            self.assertEqual(row["switch"]["losses"], [128, 160, 32])
        self.assertEqual(rows[-1]["switch"]["stored_delay"], 3)

    def test_relearn_and_return_against_strict_clock(self):
        for swapped in (False, True):
            previous = (None, None)
            for phase in model.transition(swapped):
                self.assertEqual(phase["test"]["masks"], 768)
                self.assertEqual(phase["test"]["worst_margin"], F(1, 4))
                for i, rows in enumerate(phase["series"]):
                    self.assertEqual([r["stored_delay"] for r in rows],
                                     [previous[i], previous[i], phase["physical"][i]])
                    self.assertTrue(all(r["strict"]["stored_delay"] is None for r in rows))
                previous = phase["physical"]


if __name__ == "__main__":
    unittest.main()
