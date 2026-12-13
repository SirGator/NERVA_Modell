from itertools import product
import unittest

from . import outcome_history as h


class OrderTests(unittest.TestCase):
    def test_equal_and_nested_histories(self):
        same = h.bound([[0,1]],[0],2)
        nested = h.bound([[0,1],[1]],[0],2)
        self.assertEqual((same["equal"],same["minimum"]),(1,1))
        self.assertEqual((nested["equal"],nested["minimum"]),(0,1))
        self.assertEqual(h.bound([[0,1],[1],[0]],[0],2)["minimum"],0)

    def test_every_two_image_alphabet_on_three_contacts(self):
        masks = [[i for i in range(3) if n & (1<<i)] for n in range(8)]
        for a,b in product(masks,repeat=2):
            c = h.signatures([a,b],3)
            admissible = [set(m) for m in masks if all(j in m or c[i]&~c[j] for i in m for j in range(3))]
            for goal in masks:
                result = h.bound([a,b],goal,3)
                expected = min(len(m^set(goal)) for m in admissible)
                self.assertEqual(result["minimum"],expected)
                self.assertIn(set(result["witness"]),admissible)
                self.assertEqual(h.bound([b,a,b,a],goal,3),result)

    def test_incomplete_or_repeated_patterns(self):
        self.assertEqual(h.bound([], [0],2)["missing"],1)
        for img in [[0,0],[2],[-1]]:
            with self.assertRaises(ValueError):
                h.bound([img],[0],2)
