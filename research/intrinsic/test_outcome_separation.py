import unittest

from . import outcome_separation as s


class OutcomeSeparationTest(unittest.TestCase):
    def test_optimum_against_all_masks_in_small_universe(self):
        subsets = [{j for j in range(5) if n & (1 << j)} for n in range(32)]
        for x in subsets:
            for y in subsets:
                answer = s.solve(x, y)
                optimum = max(min(len(x)-16*len(x ^ mask), len(y)-16*len(y ^ mask))
                              for mask in subsets)
                self.assertEqual(answer["highest_threshold"], optimum)
                self.assertEqual(answer["bonus"], max(0,8-optimum))
                self.assertEqual(min(answer["drives"]["witness"]), optimum)
                self.assertEqual(sum(answer["split"]), len(x ^ y))

    def test_threshold_rounding_requires_integer_distances(self):
        x, y = set(range(23)), set(range(1,24))
        answer = s.solve(x, y)
        self.assertEqual(answer["radii"], [0,0])
        self.assertEqual(answer["highest_threshold"], 7)
        self.assertEqual(answer["bonus"], 1)
        self.assertFalse(answer["possible"])
        self.assertTrue(s.solve(x | {80}, y | {80})["possible"])
        self.assertEqual(s.solve({2,3}, {2,3})["bonus"], 6)

    def test_witness_is_deterministic_and_attains_required_bonus(self):
        x, y = list(range(247)), list(range(215))+list(range(250,257))
        result = s.solve(x, y)
        self.assertEqual(result["sizes"], [247,222])
        self.assertEqual(result["distance"], 39)
        self.assertEqual(result["split"], [20,19])
        self.assertEqual(result["drives"]["witness"], [-73,-82])
        self.assertEqual(result["bonus"], 90)
        self.assertEqual(result, s.solve(x[::-1], y[::-1]))
        for line in ("x","y"):
            self.assertLess(min(result["drives"][line])+90, 8)

    def test_arrival_belongs_to_previous_key_not_current_proposal(self):
        previous = dict(trial=1,slot=3,sent=[],external=["ret"],after="shown")
        row = dict(trial=1,slot=4,executed=[],task=9,image="shown")
        self.assertEqual(s.arrival(previous, row), "Y")
        row.update(task=8)
        self.assertEqual(s.arrival(previous, row), "X")
        previous.update(external=["d"])
        self.assertEqual(s.arrival(previous, row), "d")
        previous.update(external=[],sent=["ret"],slot=15)
        row.update(executed=["ret"],slot=16,image="reset")
        self.assertEqual(s.arrival(previous, row), "own")
        row.update(executed=[])
        with self.assertRaises(ValueError):
            s.arrival(previous, row)

    def test_repeated_outcomes_are_not_distinct_and_reset_is_separate(self):
        x, y = list(range(8)), list(range(8,16))
        events = [dict(active=x, after=x),dict(active=x, after=x),dict(active=y,after=x)]
        lines = dict(witness=x)
        result = s.score_own(events, lines, 256, "active")
        self.assertEqual((result["windows"],result["distinct"]), (3,2))
        self.assertEqual(result["witness"]["hits"], 2)
        self.assertEqual(result["witness"]["distinct_hits"], 1)
        self.assertEqual(result["witness"]["raised"], 3)
        self.assertEqual(result["witness"]["distinct_raised"], 2)
        self.assertEqual(s.score_own(events, lines, 0, "after")["witness"]["hits"], 3)


if __name__ == "__main__":
    unittest.main()
