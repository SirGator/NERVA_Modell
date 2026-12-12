"""E6 checks for partial success, stopped responses and timing."""
from collections import Counter
from unittest import TestCase

from .context_scale import PHASES, PRACTICE, WINDOW, schedule, summarize
from .run import KEYS


class ScalingTests(TestCase):
    def setUp(self):
        self.rows = list(schedule(7611))
        self.letters = [s[3] for s in self.rows if s[0] == "shift"]

    def test_fragment_count_and_times(self):
        train = self.rows[:PRACTICE]
        self.assertEqual(len(train), 320)
        self.assertEqual(sum(r[4] for r in train), WINDOW*128)
        fragments = ["".join(r[3] for r in train if r[1] == trial) for trial in range(128)]
        self.assertEqual(len(set(fragments)), 16)
        self.assertEqual(set(Counter(fragments).values()), {8})
        for phase in PHASES:
            tests = [r for r in self.rows if r[0] == phase]
            self.assertEqual(len(tests), 48)
            self.assertEqual(sum(r[4] for r in tests), 16*WINDOW)
            for i in range(0, 48, 6):
                path = "".join(r[3] or "" for r in tests[i:i+6])
                self.assertNotIn(path, fragments)
                self.assertIn(path[:3], fragments)
                self.assertIn(path[2:], fragments)

    def test_both_branches_are_needed(self):
        fixed = self.letters.copy()
        after = {}
        for i in range(0, len(fixed), 6):
            fixed[i+2] = after.setdefault(fixed[i+1], fixed[i+2])
        result = summarize(self.letters, fixed)
        self.assertEqual((result["third"], result["forks"]), (4,0))

    def test_second_symbol_and_silence_are_scored_separately(self):
        partial = self.letters.copy()
        partial[1] = None
        partial[11] = KEYS[0]
        result = summarize(self.letters, partial)
        self.assertEqual((result["third"], result["forks"],result["prefix4"],result["prefix6"]),
                         (8,3,7,6))
        self.assertEqual(summarize(self.letters, self.letters)["forks"], 4)
