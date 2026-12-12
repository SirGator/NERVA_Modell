"""Check the exact reference against every order of small multisets."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import factorial
from unittest import TestCase

from .phase_fragments import distribution, group, occurrences


class Fragments(TestCase):
    def test_orders(self):
        for taps, target in (("", "ls"), ("l", "ls"), ("llss", "ls"), ("lslsx", "ls"),
                             ("ppwwddx", "pwd"), ("ssllls", "ls"), (["l", "ret", "s", "s"], "ls")):
            counts = Counter(occurrences(order, target) for order in permutations(taps))
            expected = [Fraction(counts[i], factorial(len(taps))) for i in range(max(counts)+1)]
            self.assertEqual(distribution(taps, target), expected)

    def test_trials_cannot_join(self):
        one = group([dict(taps=["l"], trial=1), dict(taps=["s"], trial=2)], "ls")
        self.assertEqual((one["observed"], one["distribution"]), (0, ["1"]))
        two = group([dict(taps="ls", trial=i) for i in (0, 1)], "ls")
        self.assertEqual((two["observed"], two["at_least"], two["mean"]), (2, "1/4", "1"))

    def test_no_repeated_letters(self):
        with self.assertRaises(ValueError):
            distribution("llls", "ll")
