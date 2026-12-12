import unittest
from itertools import product

from .correction_control import matched


class Control(unittest.TestCase):
    def test_exact_conditional_distributions(self):
        for trace in map("".join,product("CS",repeat=4)):
            reference = ["".join(t) for t in product("CS",repeat=4) if t.count("C") == trace.count("C")]
            scores = [sum(a==b for a,b in zip(t,"CSCS",strict=True)) for t in reference]
            actual = matched([trace])
            self.assertEqual(actual["total"],len(reference))
            self.assertEqual(actual["at_least_hits"],sum(s >= scores[reference.index(trace)] for s in scores))
            self.assertEqual(actual["at_least_full"],1 if trace == "CSCS" else len(reference))

    def test_groups_are_separate(self):
        self.assertEqual(matched(["CCCC","SSSS"])["hist"],[[4,0,1]])
        pair = matched(["CSCS","CSCS"])
        self.assertEqual((pair["total"],pair["at_least_hits"],pair["at_least_full"]),(36,1,1))
        with self.assertRaisesRegex(ValueError,"output"):
            matched(["CS?S"])
