"""E-26 checks for timing, feedback, and changing a learned route."""
from fractions import Fraction as F
from itertools import product
import unittest

from . import delayed_sensor as model


class DelayedSensor(unittest.TestCase):
    def test_all_sensor_and_calibration_error_corners(self):
        for coupling in (F(-3, 4), F(0), F(3, 4), F(7, 8)):
            for a, b, c, d, noise in product((-model.EPS, model.EPS), repeat=5):
                pairs = ((a, coupling + b), (1 + c, 1 + coupling + d))
                low, high = model.coupling_bounds(pairs)
                self.assertLessEqual(low, coupling)
                self.assertLessEqual(coupling, high)
                self.assertLessEqual(high - low, 4 * model.EPS)
                for source, spike in product((0, 1), repeat=2):
                    value = source + spike * coupling + noise
                    self.assertEqual(model.reference(value, spike, (low, high)), source)

    def test_zero_absent_and_ambiguous_are_distinct(self):
        bounds = (F(0), F(0))
        self.assertEqual(model.reference(F(0), 0, bounds), 0)
        self.assertIsNone(model.reference(None, 0, bounds))
        self.assertIsNone(model.reference(F(0), 0, None))
        self.assertIsNone(model.reference(model.MID - model.EPS, 0, bounds))
        self.assertEqual(model.reference(model.MID + model.EPS, 0, bounds), 1)
        self.assertIsNone(model.coupling_bounds(((0, None), (1, 2))))
        self.assertIsNone(model.coupling_bounds(((0, 1), (1, 1))))

    def test_each_predecessor_occurs_once_per_current_cue(self):
        adjacent = list(zip((model.ORDER[-1], *model.ORDER[:-1]), model.ORDER, strict=True))
        self.assertCountEqual(adjacent, product(range(4), repeat=2))

    def test_only_late_measurements_distinguish_the_worlds(self):
        for channel in (0, 1):
            direct, swapped = (model.capture(channel, route) for route in (False, True))
            for left, right in zip(direct, swapped, strict=True):
                for a, b in zip(left, right, strict=True):
                    for x, y in zip(a, b, strict=True):
                        self.assertEqual((x.cue, x.spike), (y.cue, y.spike))
                        _, first, second = x.cue.active
                        self.assertEqual(x.later == y.later, first == second)

    def test_paths_follow_sensor_data(self):
        for channel, swapped in product((0, 1), (False, True)):
            panels = model.experiments(channel, swapped)
            self.assertEqual(panels["corrected"], panels["cut"])
            self.assertEqual(panels["raw"], panels["self"])
            predictor, _ = model.learn(panels["corrected"])
            for bits in model.PATTERNS:
                expected = (bits[::-1] if swapped else bits)[channel]
                for background in (F(0), F(5, 4)):
                    self.assertEqual(predictor.predict(model.make_cue(bits, background)), expected)

    def test_shifted_measurements_do_not_publish_total_suppression(self):
        panels = model.experiments(0, False)["previous"]
        predictor, report = model.learn(panels)
        self.assertEqual(report["nominal_gap"], 0)
        self.assertEqual(report["proposed"]["gains"], (F(5, 4), 1, 1))
        self.assertFalse(report["accepted"])
        self.assertEqual(predictor, model.INITIAL)

    def test_prior_spike_controls_feedback_after_switch(self):
        bounds = model.coupling_bounds(model.calibration_pairs(0))
        old, _ = model.learn(model.training_panels(model.capture(0, False), bounds))
        tape = model.capture(0, True, old)
        cut = model.capture(0, True, old, cut=True)
        panels = model.training_panels(tape, bounds)
        self.assertEqual(panels, model.training_panels(cut, None, "raw"))
        for blocks in tape:
            for block in blocks:
                for trace in block:
                    self.assertEqual(trace.spike, trace.cue.active[1])
        self.assertEqual(model.learn(panels, old)[0], old)
        self.assertEqual(model.learn(panels, old, release=True)[0].gains, (F(5, 4), 1, 0))
        prior = model.training_panels(model.capture(0, False, old), bounds)
        for idx in range(3):
            mixed = list(prior)
            mixed[idx] = panels[idx]
            self.assertEqual(model.learn(mixed, old, release=True)[0], old)
        self.assertEqual(model.learn([(), (), ()], old, release=True)[0], old)

    def test_full_experiment(self):
        results = model.run()
        for world in ("straight", "swapped"):
            arms = results[world]
            self.assertEqual(arms["corrected"]["test"]["masks"], 48)
            self.assertEqual(arms["raw"]["test"]["masks"], 16)
            self.assertEqual(arms["disconnected"]["references"], 192)
            self.assertEqual(arms["invalid"]["references"], 0)
        self.assertEqual(results["reversal"]["switched"], results["swapped"]["corrected"]["deployed"])
        self.assertEqual(results["reversal"]["restored"], results["straight"]["corrected"]["deployed"])


if __name__ == "__main__":
    unittest.main()
