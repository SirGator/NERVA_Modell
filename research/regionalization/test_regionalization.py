"""Run with python -m unittest regionalization.test_regionalization."""

import unittest
import numpy as np
from .analysis import match, margins, preference, dissociations, check
from .report import paired
from .trial import BLOCKS, WIDTH, sensory, independent, unpack
from .inputs import twins, swap
from .stability import ari


class Regionalization(unittest.TestCase):
    def test_equal_counts_and_heldout(self):
        x, _ = sensory(91, 128)
        y = independent(x, 94)
        self.assertFalse(np.array_equal(x[:BLOCKS], y[:BLOCKS]))
        np.testing.assert_array_equal(x[BLOCKS:], y[BLOCKS:])
        for a, b in zip(x, y, strict=True):
            np.testing.assert_array_equal(unpack(a).sum(axis=1), unpack(b).sum(axis=1))

    def test_ties(self):
        w = np.eye(4, dtype=np.float32)
        out = np.array([[1], [1], [0], [0]])
        self.assertEqual(margins(w, out, np.array([0]))[0], 0)
        self.assertGreater(margins(w, out, np.array([[0, 1]]))[0], 0)
        self.assertEqual(margins(w, out + np.array([[0], [0], [1], [0]]), np.array([[0, 1]]))[0], 0)
        self.assertEqual(preference(np.arange(4), np.ones((4, 4))), {})

    def test_two_directions(self):
        rows = [dict(family=0, v=[3, 0]), dict(family=1, v=[0, 0])]
        self.assertEqual(dissociations(rows, "v"), 0)
        rows[1]["v"][1] = 1
        self.assertEqual(dissociations(rows, "v"), 1)

    def test_matching(self):
        features = np.tile(np.arange(12).reshape(6, 2), (2, 1))
        ids = np.array([1, 4, 0])
        controls = match(ids, features, np.random.default_rng(42))
        self.assertEqual(set(controls), {7, 10, 6})
        x, y = twins(np.arange(6) < 3, np.array([3, 5, 3, 3, 5, 5]), np.arange(6))
        self.assertEqual(len(x), 2)
        self.assertTrue(all(y >= 3))
        self.assertEqual(len(set(y)), len(y))

    def test_edges_and_tampering(self):
        n = 64
        e = (np.arange(n)[:, None] - np.arange(1, WIDTH + 1)) % n
        z = swap(e, 31)
        pre = np.eye(n, dtype=np.uint8)
        out = np.zeros_like(pre)
        t = np.full((n, 1), 2)
        check(z, t, [pre], [out])
        self.assertFalse(np.array_equal(e, z))
        out[0, 0] = 1
        with self.assertRaisesRegex(ValueError, "volley"):
            check(z, t, [pre], [out])
        z[0, 1] = z[0, 0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            check(z, t, [], [])

    def test_paired_statistics(self):
        self.assertEqual(paired(np.ones(8))["p"], 2 / 256)
        self.assertEqual(paired(np.zeros(8))["p"], 1.0)
        a = np.array([0, 0, 1, 1])
        self.assertEqual(ari(a, a ^ 1), 1.0)
        self.assertEqual(ari(a, np.arange(4) % 2), -0.5)
