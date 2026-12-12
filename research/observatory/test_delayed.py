import itertools
import unittest

from . import delayed


class DelayedTests(unittest.TestCase):
    def test_exact_quartet_bound_and_one_error(self):
        for choices in itertools.product(([], ["a"], ["d"]), repeat=4):
            r = delayed.quartet(choices)
            self.assertLessEqual(r["hits"] + max(r["changes"], r["collisions"]), 4)
            self.assertEqual(r["hits"] == 4, r["order"] == "adad")
            self.assertEqual(r["swapped"] == 4, r["order"] == "dada")
        self.assertEqual(delayed.quartet([["a"], ["d"], ["a"], ["a"]]),
                         dict(order="adaa", hits=3, swapped=1, changes=1, collisions=1))
        with self.assertRaises(ValueError):
            delayed.quartet([[], [], [], ["a", "d"]])

    def test_early_success_and_late_silence(self):
        responses = [[dict(keys=[letter])] + [dict(keys=[])]*7 for letter in "adad"]
        result = delayed.readings(responses)
        self.assertEqual(result["at"]["1"]["hits"], 4)
        self.assertEqual(result["at"]["8"]["hits"], 0)
        self.assertEqual(result["different_traces"], 2)
        self.assertEqual(result["actions"], 4)
        intact = dict(responses=responses)
        with self.assertRaisesRegex(ValueError, "blockade"):
            delayed.panel(dict(intact=intact, sham=intact, no_vision=dict(intact, ids=[1])))

    def test_action_controls(self):
        for arm in delayed.ARMS:
            self.assertEqual(delayed.feedback([], arm), [])
        self.assertEqual(delayed.feedback(["a"], "swapped"), ["d"])
        self.assertEqual(delayed.feedback(["d"], "nocopy"), [])
        self.assertEqual(delayed.feedback(["a"], "static"), ["a"])
