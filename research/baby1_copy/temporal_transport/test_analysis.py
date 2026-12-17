"""Small counterexamples for the timing assay and checks against its physical codes."""

import unittest
from collections import Counter

from .analysis import addresses, score
from .capture import panel, quorum, schedule


class TimingTest(unittest.TestCase):
    def test_exact_absolute_and_relative(self):
        a = (2595, 2668)
        b = (2549, 2637)
        shifted = tuple(t - 40 for t in a)
        self.assertEqual(score(a, a, b), "correct")
        self.assertEqual(score(shifted, a, b), "wrong")
        self.assertEqual(score(shifted, a, b, True), "correct")
        # A gap can switch even if both absolute times are closer to A.
        jitter = (a[0] - 8, a[1] + 8)
        self.assertEqual(score(jitter, a, b), "correct")
        self.assertEqual(score(jitter, a, b, True), "wrong")

    def test_missing_and_tied_templates_fail(self):
        for relative in (False, True):
            a = (5, 8)
            self.assertEqual(score((5, 7), a, a, relative), "tie")
            for position in range(3):
                vectors = [a, a, (2, 9)]
                vectors[position] = (5, None)
                self.assertEqual(score(*vectors, relative), "missing")

    def test_first_and_quorum(self):
        self.assertEqual(addresses([(2, 1112), (3, 1112), (5, 1110)], 768), (5, 2))
        self.assertEqual(addresses([(1, 342), (4, 1112)], 768), (None, 4))
        self.assertEqual(quorum([(1, 1504), (2, 1504), (3, 1505), (4, 1532)]),
                         [3] + [None] * 6)

    def test_equal_per_address_dose_and_timing(self):
        _, codes = next(panel())
        arms = list(schedule(codes, 92700))
        self.assertEqual(len(arms), 114)
        self.assertEqual(arms, list(schedule(codes, 92700)))
        for i in range(0, len(arms), 3):
            early, merged, late = (r["pulses"] for r in arms[i:i + 3])
            self.assertEqual(early, late[:2])
            self.assertEqual([p[:2] for p in early], [p[:2] for p in merged])
            self.assertEqual(sum(p[2] for p in early), 2.25)
            for pulses in (merged, late):
                totals = Counter()
                for _, cell, charge in pulses:
                    totals[cell] += charge
                self.assertEqual(totals, {342: 2.25, 344: 1.125})
