import unittest
from itertools import product

from . import silence


class SilenceTests(unittest.TestCase):
    def test_idle_classes(self):
        for motor, keys, label in (([0, 0], [], "silent"), ([4, 4], [], "tie"),
                                   ([4, 4], ["d"], "d"), ([1, 0], ["a"], "a")):
            self.assertEqual(silence.outcome(dict(motor=motor, keys=keys)), label)
        for motor, keys in (([0, 0], ["a"]), ([0, 1], []), ([4, 5], ["a"]),
                            ([-1, 1], ["d"]), ([1, 1], ["s"])):
            with self.assertRaises(ValueError):
                silence.outcome(dict(motor=motor, keys=keys))

    def test_block_boundaries(self):
        rows = [dict(motor=[0, 0], keys=[])]*95
        with self.assertRaises(ValueError):
            silence.blocks(rows)
        rows.insert(24, dict(motor=[1, 1], keys=[]))
        self.assertEqual(silence.blocks(rows)[1], {"silent": 23, "tie": 1})

    def test_worst_block_takes_priority_over_total_then_highest_scale(self):
        def balanced(n):
            return dict(a=n, d=n, silent=24-2*n)

        def runs(n):
            return {(s, m): dict(blocks=[balanced(n)]*4)
                    for s, m in product(silence.SEEDS, silence.MASSES)}

        self.assertIsNone(silence.rank(runs(0))["selected"])
        cases = runs(3)
        self.assertEqual(silence.rank(cases)["selected"], 8)
        cases[71, 2]["blocks"][0] = balanced(4)
        self.assertEqual(silence.rank(cases)["selected"], 2)
        cases[72, 2]["blocks"] = [balanced(n) for n in (8, 8, 8, 2)]
        self.assertEqual(silence.rank(cases)["selected"], 8)
