"""Small exact checks for gated control statistics."""
from collections import Counter
from itertools import permutations
from math import perm
from unittest import TestCase

from .phase_imitation import statistics, PORTS, TARGETS


class Imitation(TestCase):
    def test_silence_asymmetry(self):
        cases = [(k, "l", None) for k in TARGETS]*8
        report = statistics(cases)
        self.assertEqual((report["delta"], report["switches"], report["emission_difference"]), (8, 40, 40))
        self.assertEqual(report["histogram"], {8: 5*perm(28, 4), 0: perm(28, 5)})
        self.assertEqual(statistics([(k, b, a) for k, a, b in cases])["delta"], -8)

    def test_paired_cancellation(self):
        cases = [("l", "l", "p"), ("l", "p", "l"), ("w", None, None), ("d", "d", "d")]
        report = statistics(cases)
        self.assertEqual((report["gained"], report["lost"], report["both"]), (1, 1, 1))
        self.assertEqual(report["histogram"], {0: perm(29, 5)})

    def test_signed_assignment(self):
        cases = [("l", "s", None), ("l", "p", "s"), ("p", "p", "ret"), ("p", "p", "ret")]
        hist = Counter()
        for pair in permutations(PORTS, 2):
            keys = dict(zip(("l", "p"), pair))
            hist[sum((a == keys[k])-(b == keys[k]) for k, a, b in cases)] += perm(27, 3)
        self.assertEqual(statistics(cases)["histogram"], hist)
