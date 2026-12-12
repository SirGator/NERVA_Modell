import unittest
from itertools import product

from . import habituation as h
from .guest import Boards


class PairedExposures(unittest.TestCase):
    def test_matched_probes(self):
        plan = h.plan()
        self.assertEqual(len(plan), 64)
        self.assertEqual(set(plan), set(product(h.SEEDS, [False, True], 'ad', h.GAPS, 'ad')))
        for x, y in zip(plan[::2], plan[1::2]):
            self.assertEqual(x[:-1], y[:-1])
            self.assertNotEqual(x[-1], y[-1])

    def test_timing_and_physical_positions(self):
        for seed, _, side, gap, probe in h.plan():
            stages = h.stages(seed, side, gap, probe)
            self.assertEqual(sum(stage[1] for stage in stages[:3]), 23)
            self.assertEqual(sum(stage[1] for stage in stages), h.STEPS)
            for i, key in [(1, side), (3, probe)]:
                reset, tap = stages[i][2]
                board = Boards(cycle_left=reset == 'f1')
                board.press(tap)
                self.assertEqual(board.position, [1, 0] if key == 'a' else [0, 1])
            self.assertEqual(stages[-1][:2], ('free', 12))
        with self.assertRaises(ValueError):
            h.stages(71, 'a', 2, 'd')

    def test_field_is_only_construction_difference(self):
        for seed in h.SEEDS:
            inactive = h.settings(seed, False)
            self.assertEqual(dict(inactive, neuromodulation=True), h.settings(seed, True))
            self.assertTrue(inactive["pair_stdp"] and inactive["rate_correction"])
