"""Synthetic safeguards for the three caret switches on REST K."""
from itertools import product
import unittest

import numpy as np

from . import caret as c


def cases():
    return {bits: dict(end=22, observed=dict(keys=["a"] if bits[3] else []))
            for bits in product(range(2), repeat=4)}


class Caret(unittest.TestCase):
    def test_require_exact_position_width_color_and_neighbor(self):
        image = np.full((5, 6, 3), 255, dtype=np.uint8)
        diff = dict(outside_roi=4, outside_xyxy_exclusive=[2, 1, 3, 5])
        c.check_caret(image, 2, 1, 4, diff, False)
        image[1:, 2] = 13
        c.check_caret(image, 2, 1, 4, diff, True)
        for column, visible in [(2, False), (1, True)]:
            with self.assertRaises(ValueError):
                c.check_caret(image, column, 1, 4, diff, visible)
        image[1, 3] = 13
        with self.assertRaises(ValueError):
            c.check_caret(image, 2, 1, 4, diff, True)

    def test_each_of_eight_pairs_is_counted_when_all_windows_are_reached(self):
        stats = c.contrasts(cases())
        self.assertEqual(stats["caret21"], dict(reached=8, changed=8))
        for key in ("glyph", "caret11", "caret14"):
            self.assertEqual(stats[key], dict(reached=8, changed=0))

    def test_duplicate_futures_are_ignored_and_unreached_carets_are_excluded(self):
        trials = cases()
        for last in (0, 1):
            trials[1, 0, 1, last] = dict(end=20, observed=dict(keys=["d"]))
        stats = c.contrasts(trials)
        self.assertEqual(stats["caret21"], dict(reached=7, changed=7))
        for key in ("glyph", "caret11", "caret14"):
            self.assertEqual(stats[key], dict(reached=7, changed=1))

    def test_input_cannot_change_an_earlier_choice(self):
        trials = cases()
        trials[1, 0, 1, 1] = dict(end=20, observed=dict(keys=["d"]))
        with self.assertRaisesRegex(ValueError, "preceding"):
            c.contrasts(trials)
