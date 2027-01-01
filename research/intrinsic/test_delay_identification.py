"""Temporal alignment, evidence and abstention checks for E-27."""
from collections import Counter
from dataclasses import replace
from itertools import product
import unittest

from . import delay_identification as model


class DelayIdentification(unittest.TestCase):
    def test_scored_windows_cover_the_full_product(self):
        for width in (3, 4):
            cycle = model.covering_cycle(width)
            for order in (cycle, cycle[::-1]):
                tape = model.with_prefix(order)
                windows = [tape[t-width:t] for t in range(model.PREFIX, len(tape))]
                self.assertCountEqual(windows, product(range(4), repeat=width))

    def test_all_hidden_delays_and_routes(self):
        for channel, swapped, delay in product((0, 1), (False, True), model.DELAYS):
            panels = model.observe(channel, delay, swapped)
            state, report = model.identify(panels, delays=(3, 2, 1))
            self.assertEqual(report["status"], "accepted")
            self.assertEqual(state.delay, delay)
            for panel in panels:
                for history, target in panel:
                    self.assertEqual(target, history[delay - 1].active[1 + (channel ^ swapped)])
                for other in set(model.DELAYS) - {delay}:
                    counts = Counter((history[other - 1], y) for history, y in panel)
                    self.assertEqual(len(counts), 16)
                    self.assertEqual(set(counts.values()), {8})

    def test_same_sensor_ticks_and_previous_action_for_every_guess(self):
        tape = model.capture(1, 3, False)
        cut = model.capture(1, 3, False, cut=True)
        for series in (tape, cut):
            for rows in series:
                rows[5] = replace(rows[5], reading=None)
        bounds = model.e26.coupling_bounds(model.e26.calibration_pairs(1))
        observations = model.observations(tape, bounds)
        self.assertEqual(observations, model.observations(cut, None, raw=True))
        self.assertEqual(model.identify(observations)[1]["valid"], [127] * 3)
        truncated = [(history[:2], y) for history, y in observations[0]]
        with self.assertRaises(ValueError):
            model.identify([truncated] * 3)

    def test_equal_voltage_alone_is_not_a_conflict(self):
        left = model.e26.make_cue((1, 0), 0)
        right = model.e26.make_cue((0, 1), 0)
        self.assertEqual(left.drive, right.drive)
        self.assertEqual(model.conflicts([((left,), 1), ((right,), 0)], 1), 0)
        self.assertEqual(model.conflicts([((left,), 1), ((left,), 0)], 1), 1)

    def test_unique_consistency_does_not_guarantee_a_margin(self):
        # A single linear threshold cannot realize XOR, even with the right clock.
        panels = model.observe(0, 1, False)
        xor = [[(h, h[0].active[1] ^ h[0].active[2]) for h, _ in p] for p in panels]
        state, report = model.identify(xor)
        self.assertEqual(report["consistent"], [1])
        self.assertEqual(report["status"], "no_margin")
        self.assertIsNone(state.delay)

    def test_a_single_disambiguating_series_does_not_replace_memory(self):
        prior, _ = model.identify(model.observe(0, 2, False))
        pairs = tuple(pair * 2 for pair in product(range(4), repeat=2))
        ambiguous = model.observe(0, 3, False, prior, pairs)
        varied = model.observe(0, 3, False, prior)
        for i in range(3):
            mixed = list(ambiguous)
            mixed[i] = varied[i]
            state, report = model.identify(mixed, prior)
            self.assertEqual(report["consistent"], [3])
            self.assertEqual(report["status"], "unconfirmed")
            self.assertEqual(state, prior)
        self.assertEqual(model.identify(varied, prior)[0].delay, 3)

    def test_controls(self):
        alias = model.ambiguous_timing()
        self.assertEqual(alias["period_two"]["consistent"], [1, 3])
        self.assertIsNone(alias["from_empty"])
        horizon = model.horizon_control()
        self.assertEqual(horizon["period_three"]["short"]["consistent"], [1])
        self.assertEqual(horizon["period_three"]["extended"]["consistent"], [1, 4])
        self.assertEqual(horizon["all_histories"]["short"]["consistent"], [])
        self.assertEqual(horizon["all_histories"]["extended"]["consistent"], [4])
        echo = model.feedback_control()
        self.assertEqual(echo["raw"]["consistent"], [1])
        self.assertEqual(echo["corrected"]["status"], "missing_class")

    def test_timing_alone_changes_forecast_success(self):
        for swapped in (False, True):
            phases = model.transition(swapped)
            self.assertEqual([x["test"]["masks"] for x in phases], [768, 768, 768])
            self.assertEqual([x["fixed_one"]["masks"] for x in phases], [192, 384, 192])
            for i in (0, 1):
                predictors = [x["learned"][i]["predictor"] for x in phases]
                self.assertEqual(predictors, [predictors[0]] * 3)


if __name__ == "__main__":
    unittest.main()
