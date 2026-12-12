from collections import Counter
import unittest

from . import mixed, counter


class MixedTests(unittest.TestCase):
    def test_blind_probes_cover_distinct_pairs_both_orders(self):
        for seed in (7811,7813):
            pictures = mixed.probes(seed)
            self.assertEqual(len(pictures),56)
            self.assertEqual(len(set(pictures)),56)
            self.assertEqual(Counter(map(mixed.expected,pictures)),{"a":31,"d":23,None:2})
            self.assertEqual(set(mixed.MIXED),{c+d for c in "bekw" for d in "bekw" if c!=d})
            self.assertEqual(list(map(mixed.expected,mixed.MIXED)),["d"]*12)
            self.assertEqual(mixed.expected("d"),"d")
        with self.assertRaises(ValueError):
            mixed.expected("ee\n")

    def test_split_at_fifth_singleton_preserves_lesson_and_isolation(self):
        steps = list(mixed.units())
        self.assertEqual([b[3] for b in steps],[9,56,15,56,10,56,14,56])
        for first in "xy":
            early = mixed.demonstrations(first+"5")
            later = mixed.demonstrations(first+"12")
            self.assertEqual(sum(c!="xx" for c in early),5)
            self.assertEqual(early+later,counter.demonstrations(first+"1"))
        self.assertEqual([b[4] for b in steps[::2]],["x450-24","x5","y450-24","y5"])
        self.assertTrue(all(b[2]=="blind" and b[5] is None for b in steps[1::2]))


class ScoreTests(unittest.TestCase):
    def test_duplicates_do_not_count_as_mixed(self):
        from .mixed_score import scores
        table = {c:mixed.expected(c) for c in mixed.DISPLAYS}
        self.assertEqual(scores(table)["hits"],dict(previous=24,single=12,double=4,mixed=12,own=2))
        for c in mixed.MIXED:
            table[c] = "a"
        state = scores(table)
        self.assertEqual((state["new"],state["hits"]["mixed"],state["complete"]),(16,0,False))
        del table["  "]
        with self.assertRaises(ValueError):
            scores(table)

    def test_fixed_width_and_silence_fail(self):
        from .mixed_score import scores
        state = scores({c:"a" if len(c)==1 else "d" for c in mixed.DISPLAYS})
        self.assertEqual(state["new"],20)
        self.assertEqual(scores(dict.fromkeys(mixed.DISPLAYS))["new"],0)
