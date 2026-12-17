"""Small counterexamples for identity and time-only distinctions."""

from unittest import TestCase

from .analysis import compare, triple


class Effects(TestCase):
    def test_only_second_pulse_separates_coarse_codes(self):
        row = triple([], [[1100, 0], [1120, 1]], [[1110, 0], [1130, 1], [2310, 0]])
        self.assertEqual((row["exact"], row["binned"], row["counts"]), (1, 1, 1))
        self.assertEqual((row["first_only_bins"], row["strict"]), (0, 0))

    def test_requires_two_new_addresses_per_outcome(self):
        wait = [[500, 7]]
        a = [[500, 7], [500, 8], [500, 9]]
        b = [[500, 7], [500, 10]]
        self.assertEqual(triple(wait, a, b)["strict"], 0)
        self.assertEqual(triple(wait, a, b + [[500, 11]])["strict"], 1)
        self.assertEqual(compare(a, a)["added"], 0)
