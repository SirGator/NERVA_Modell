"""Synthetic controls for H155 ordered pattern counts."""
import unittest

import numpy as np

from .ordered_fields import DISTANCES, counts, encode


def naive(gray):
    h, w = gray.shape

    def field(y, x):
        value = 0
        for dy in (0, 1):
            for dx in (0, 1):
                if y+dy < h and x+dx < w and gray[y+dy, x+dx] <= 71:
                    value += 2**(2*dy+dx)
        return value

    codes = [[field(y, x) for x in range(w)] for y in range(h)]
    result = np.zeros(4096, dtype=np.int64)
    for y in range(h):
        for x in range(w):
            start = 16*codes[y][x]
            for i, d in enumerate((4, 8, 16, 24, 32, 48, 64, 96)):
                if x+d < w:
                    result[256*i+start+codes[y][x+d]] += 1
                if y+d < h:
                    result[2048+256*i+start+codes[y+d][x]] += 1
    return result


class OrderedFields(unittest.TestCase):
    def test_reference_and_totals(self):
        rng = np.random.default_rng(71)
        for h, w in ((1, 1), (1, 6), (7, 1), (4, 4), (13, 17), (99, 103)):
            gray = rng.integers(0, 154, (h, w), dtype=np.int16)[:, ::-1]
            hist = counts(gray)
            self.assertEqual((hist.shape, hist.dtype), ((4096,), np.dtype(np.int64)))
            np.testing.assert_array_equal(hist, naive(gray))
            expected = [h*max(0, w-d) for d in DISTANCES]+[w*max(0, h-d) for d in DISTANCES]
            np.testing.assert_array_equal(hist.reshape(16, 256).sum(axis=1), expected)

    def test_direction_threshold_and_last_column(self):
        gray = np.array([[71, 72, 72, 72, 72]], dtype=np.int16)
        for image, index in ((gray, 16), (gray[:, ::-1], 1),
                             (gray.T, 2048+16), (gray.T[::-1], 2048+1)):
            hist = counts(image)
            self.assertEqual((hist.sum(), hist[index]), (1, 1))

    def test_bottom_and_right_padding(self):
        # Two pairs. The upper pair has codes 6 and 5, the lower 1 and 1.
        gray = np.array([[153, 0, 153, 153, 0], [0, 153, 153, 153, 0]], dtype=np.int16)
        hist = counts(gray)
        self.assertEqual((hist.sum(), hist[16*6+5], hist[17]), (2, 1, 1))

    def test_constant_codes_included(self):
        self.assertEqual(counts(np.full((6, 8), 153, np.int16))[0], 24)
        self.assertEqual(counts(np.zeros((6, 8), np.int16))[255], 15)

    def test_encoding(self):
        hist = np.zeros(4096, dtype=np.int64)
        hist[:9] = [0, 1, 2, 63, 255, 256, 4064, 4065, 4096]
        hist[-1] = np.iinfo(np.int64).max
        result = encode(hist)
        self.assertEqual((result.shape, result.dtype), ((4096,), np.dtype(np.int64)))
        self.assertEqual(result[:9].tolist(), [0, 4, 5, 31, 63, 64, 254, 255, 255])
        self.assertEqual(result[-1], 255)
        self.assertFalse(result[9:-1].any())

    def test_invalid_inputs(self):
        for gray in ([-1], [[-1]], [[154]], [[0.5]]):
            with self.assertRaises(ValueError):
                counts(gray)
        for hist in (np.zeros(512, np.int64), np.full(4096, -1), np.ones(4096)):
            with self.assertRaises(ValueError):
                encode(hist)
