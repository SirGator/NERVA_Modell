"""Checks for E-25, including data missing from the balanced training panels."""
from fractions import Fraction as F
from itertools import product
import unittest

from . import inhibitory_gain as model
from . import learned_inhibition_margin as e24


class InhibitoryGain(unittest.TestCase):
    def test_smallest_maximizer_against_direct_voltage_scan(self):
        # Integer extrema give integer breakpoints. Include negative shifts and ties.
        for values in product(range(-2, 3), repeat=4):
            p0, p1, n0, n1 = values
            scores = [min(p0, p1 - g) - max(n0, n1 - g) for g in range(6)]
            proposed = model.Extrema(*values).proposal()
            self.assertEqual(proposed, scores.index(max(scores)))
            self.assertEqual(max(scores) - scores[0], proposed)

    def test_withdraw_only_the_candidate(self):
        panel = model.panel_for(0, F(11, 13), F(2, 7))
        existing = (F(3, 4), F(0), F(1, 8))
        evidence = model.measure(panel, 0, existing)
        self.assertEqual(evidence.proposal(), F(11, 13))
        for gain in (0, F(11, 13), 2):
            actual, _ = model.readout(panel, (gain, *existing[1:]))
            self.assertEqual(evidence.gap(gain), actual)

    def test_skip_missing_cell_or_complete_silence(self):
        panel = model.proxy_panel(False, False, F(1))
        old = (F(1, 4),)
        for cell in product((0, 1), repeat=2):
            partial = tuple(t for t in panel if (t.active[0], t.target) != cell)
            self.assertIsNone(model.measure(partial, 0, old))
            self.assertEqual(model.calibrate([panel, panel, partial], old), (old, []))
        self.assertEqual(model.calibrate([(), (), ()], old), (old, []))

    def test_no_drift_on_optimal_plateau(self):
        panel = tuple(model.Trial((x,), y, F(y + x * (1 + y)))
                      for y, x in product((0, 1), repeat=2))
        old = (F(3, 2),)
        self.assertEqual(model.measure(panel, 0, old).proposal(), 1)
        self.assertEqual(model.calibrate([panel] * 3, old), (old, []))

    def test_confirmation_must_accept_the_actual_magnitude(self):
        strong = model.proxy_panel(False, False, F(1))
        weak = model.proxy_panel(False, False, F(1, 4))
        self.assertEqual(model.calibrate([strong, strong, weak], (0,)), ((0,), []))

    def test_remeasure_after_editing_a_duplicate_path(self):
        panel = tuple(model.Trial((x, x), y, F(y + x))
                      for y, x in product((0, 1), repeat=2))
        gains, edits = model.calibrate([panel] * 3, (0, 0))
        self.assertEqual(sum(gains), 1)
        self.assertEqual(len(edits), 1)

    def test_match_e24_sample_by_sample(self):
        for output in (0, 1):
            paths, _, threshold, _ = e24.grow(output)
            gains = tuple(F(5, 4) if i == 0 else F(int(name in paths), 2)
                          for i, name in enumerate(e24.CANDIDATES))
            test = model.panel_for(output, *model.BASE, test=True)
            for row, sample in zip(test, e24.TEST, strict=True):
                self.assertEqual(row.target, sample[0][output])
                self.assertEqual(row.voltage(gains), e24.potential(output, sample, paths, 0))
            self.assertEqual(model.readout(model.panel_for(output, *model.BASE), gains)[1], threshold)

    def test_reversibility_and_proxy(self):
        result = model.run()
        self.assertEqual(result["restored"]["learned"], result["original"]["learned"])
        self.assertEqual(result["swapped"]["learned"]["correct_masks"], 48)
        self.assertEqual(result["swapped"]["fixed_control"]["correct_masks"], 28)
        self.assertEqual(result["proxy"]["coupled_training"]["correct_masks"], 6)
        self.assertEqual(result["proxy"]["gain_with_crossed_confirmation"], 0)
        self.assertEqual(result["disturbance"]["gain_with_crossed_confirmation"], 1)
        self.assertEqual(result["proxy"]["existing_after_one_crossed_panel"], 1)
        self.assertEqual(result["proxy"]["existing_after_three_crossed_panels"], 0)
        self.assertEqual(result["disturbance"]["existing_after_three_crossed_panels"], 1)


if __name__ == "__main__":
    unittest.main()
