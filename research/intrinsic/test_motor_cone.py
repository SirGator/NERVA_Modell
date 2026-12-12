import unittest

from .motor_cone import SIZES, origins, sources


class Deadline(unittest.TestCase):
    def test_explicit_recursion(self):
        for n in SIZES:
            previous = set()
            for j in range(64):
                base = (2*j+1)*(n//(2*64))
                previous.update([base-base%5+1, base-base%5+2])
            self.assertEqual(len(previous), 128)
            self.assertEqual(previous, sources(n))
            jump = n//8+17
            for t in range(1, 25):
                if t in (1, 4, 24):
                    self.assertEqual(previous, origins(n, t))
                    self.assertLessEqual(len(previous), 128*(1+2*(t-1)*t))
                if t < 24:
                    previous |= {(i+d) % n for i in previous for d in (-jump, -1, 1, jump)}

    def test_guard(self):
        for n, t in [(42, 4), (SIZES[0], 0), (SIZES[-1], 25)]:
            with self.assertRaises(ValueError):
                origins(n, t)
