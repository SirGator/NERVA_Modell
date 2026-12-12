import unittest
from .guest import Boards
from .run import plan, reset_key, settings


class StudyTest(unittest.TestCase):
    def test_tied_worlds(self):
        for seed in range(1903, 1907):
            left, right = Boards(True, seed), Boards(False, seed)
            for i, key in enumerate("addadaad"*8):
                old = left.position.copy()
                left.press(key)
                right.press("d" if key == "a" else "a")
                self.assertEqual(left.position, right.position[::-1])
                self.assertEqual(sum(a != b for a, b in zip(left.position, old)), 1)
                self.assertEqual(left.position[0], ("addadaad"*8)[:i+1].count("a") % 4)

    def test_pairs(self):
        self.assertEqual(len(plan()), 36)
        self.assertEqual(len(set(plan())), 36)
        for arm, seed, n, k in plan():
            self.assertIn((arm, seed, n, "a" if k == "d" else "d"), plan())
            self.assertEqual(int(reset_key(seed, k)[1:]) % 2, int(k == "a"))
            if arm == "random":
                self.assertEqual(n, 0)
                continue
            c = settings(arm, seed, n)
            self.assertTrue(c["verify"] and c["feedback"])
            self.assertEqual(c["plastic"], arm != "frozen")
            self.assertEqual(c["rate_correction"], arm != "pair")
            self.assertEqual(c["keyboard"], "ad")
