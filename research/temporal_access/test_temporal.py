"""Small adversarial examples for endpoints independent of successful acquisition."""

import unittest
from itertools import product

import numpy as np

from .analysis import memory, port, ratio
from .pairing import STAGES, success


class Readout(unittest.TestCase):
    def test_onset_excluded(self):
        spikes = [[1099, 32], [1100, 33], [2100, 31], [2100, 95], [2100, 96], [2500, 41]]
        self.assertEqual(port(spikes, 1100, 2500), {33, 95})
        self.assertEqual(port(spikes, 1100, 2100), {33})
        self.assertEqual(port(spikes, 2500, 2501), {41})

    def test_identical_totals_do_not_preserve_identity(self):
        before = {"pre": {1}, "early": {0, 1}, "rest": {2}, "final": {1, 2, 3}}
        r = memory(before)
        self.assertEqual((r["new_a"], r["new_b"], r["held"], r["both"]), (1, 1, 0, 0))
        before["final"].add(0)
        self.assertEqual(memory(before)["both"], 1)

    def test_undefined_retention(self):
        empty = np.zeros((2, 2))
        self.assertEqual(ratio(empty, empty), ([None] * 3, 4000))
        numerator = np.array([[0, 1], [0, 0]])
        (estimate, lo, hi), miss = ratio(numerator, numerator)
        self.assertEqual((estimate, lo, hi), (1, 1, 1))
        self.assertTrue(0 < miss < 4000)

    def test_selectivity_requires_the_other_output_to_be_silent(self):
        hits = {(stage, i, 2000): set() for stage, i in product(STAGES, (0, 1))}
        for j in range(3):
            hits["single", j, -1] = set()
        for stage in STAGES[1:]:
            hits[stage, 0, 2000] = {2}
        for stage in STAGES[-2:]:
            hits[stage, 1, 2000] = {3}
        self.assertEqual(success(hits, 0)["both"], 1)
        hits["early", 1, 2000] = {3}
        self.assertEqual(success(hits, 0)["both"], 0)
        hits["early", 1, 2000] = set()
        hits["quiet", 0, 2000] = {2, 3}
        self.assertEqual(success(hits, 0)["both"], 0)
