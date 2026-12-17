"""Counterexamples distinguish timing, charge and genuinely new carriers."""

import unittest

from .analysis import PRIMARY, measure, phases


class GeometryTest(unittest.TestCase):
    def test_equal_dose_and_wait(self):
        a, b = [[600, 2]], [[600, 3]]
        ok = measure(a, b, [])
        self.assertEqual((ok["strict"], ok["equal_strict"], ok["first_strict"]), (1, 1, 1))
        for bad in (measure(a, b, [[700, 4]]), measure(a, [], [])):
            self.assertEqual((bad["strict"], bad["first_strict"]), (0, 0))

    def test_collision_hidden_by_order(self):
        r = measure([[500, 7], [510, 9]], [[500, 9], [510, 7]], [])
        self.assertEqual((r["ab_exact"], r["first_strict"], r["strict"]), (1, 1, 0))

    def test_simultaneous_first_and_changed_charge(self):
        r = measure([[300, 3], [300, 6]], [[400, 4]], [])
        self.assertEqual((r["strict"], r["equal_strict"], r["first_strict"]), (1, 0, 0))
        repeat = measure([[600, 3], [1800, 3]], [[600, 3]], [])
        self.assertEqual((repeat["ab_counts"], repeat["ab_carriers"]), (1, 0))

    def test_common_offset(self):
        fields = {"grid": "test", "step": 1, "mode": PRIMARY, "split": "transfer"}
        row, = phases([(fields, ([[1250, 7]], [[1249, 7]], []))])
        self.assertEqual((row["phase_zero"], row["phase_plus_one"]), (1, 0))
        self.assertEqual((row["all_pairs_distinct"], row["no_pair_distinct"]), (1, 249))
