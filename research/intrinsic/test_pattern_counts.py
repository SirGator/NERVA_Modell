"""Synthetic controls for static full-frame dark-pattern counts."""
import unittest

import numpy as np

from .pattern_counts import counts


def naive(gray):
    height, width = gray.shape
    result = np.zeros(512, dtype=np.int64)
    for y in range(height):
        for x in range(width):
            code = 0
            for bit in range(9):
                row, col = y-1+bit//3, x-1+bit%3
                if 0 <= row < height and 0 <= col < width and gray[row, col] <= 71:
                    code |= 1 << bit
            result[code] += 1
    return result


class PatternCounts(unittest.TestCase):
    def test_reference(self):
        rng = np.random.default_rng(71)
        for shape in ((1, 1), (1, 9), (7, 1), (2, 2), (3, 5), (45, 37)):
            image = rng.integers(0, 154, shape, dtype=np.int16)
            for gray in (image, image[::-1, ::2]):
                result = counts(gray)
                self.assertEqual((result.shape, result.dtype, result.sum()),
                                 ((512,), np.dtype(np.int64), gray.size))
                np.testing.assert_array_equal(result, naive(gray))

    def test_threshold_and_solid_fields(self):
        self.assertEqual(counts(np.array([[71]], dtype=np.int16))[16], 1)
        self.assertEqual(counts(np.array([[72]], dtype=np.int16))[0], 1)
        self.assertEqual(counts(np.full((4, 7), 153, np.int16))[0], 28)
        self.assertEqual(counts(np.zeros((4, 7), np.int16))[511], 10)

    def test_top_left_corner(self):
        image = np.full((3, 4), 72, np.int16)
        image[0, 0] = 71
        expected = np.zeros(512, np.int64)
        expected[0] = 8
        expected[[1, 2, 8, 16]] = 1
        np.testing.assert_array_equal(counts(image), expected)

    def test_isolated_translation_and_separated_permutation(self):
        def display(left, right, offset=0):
            gray = np.full((12, 24), 153, np.int16)
            for glyph, x in ((left, 3+offset), (right, 14+offset)):
                gray[3:6, x:x+3] = glyph
            return gray

        a = [[0, 0, 0], [0, 153, 0], [0, 0, 0]]
        b = [[0, 153, 153], [0, 153, 153], [0, 0, 0]]
        np.testing.assert_array_equal(counts(display(a, 153)), counts(display(a, 153, 4)))
        np.testing.assert_array_equal(counts(display(a, b)), counts(display(b, a)))
        self.assertFalse(np.array_equal(counts(display(a, b)), counts(display(a, a))))

    def test_invalid_rasters(self):
        for gray in ([-1], [[-1]], [[154]], [[0.5]], [[[71]]]):
            with self.assertRaises(ValueError):
                counts(gray)
