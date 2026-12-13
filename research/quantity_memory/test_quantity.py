"""Controls for the question-specific numerical paths."""

import unittest
from .candidates import parse, render, segments
from .arithmetic import build, correct
from .school import row
from .probe import pair, expected
from .predict import winner
from .assess import branch


class QuantityTests(unittest.TestCase):
    def test_fraction(self):
        self.assertEqual(render(parse("1,243.0020")), "1243.002")
        self.assertEqual(segments(["A", "1", ".", "7", ".", "B"]), [0, 0, 0, 0, 0, 1])

    def test_ambiguous_path(self):
        a, b = [dict(index=j, op=j, score=3) for j in range(2)]
        self.assertEqual(winner(dict(best=[b, a])), a)
        self.assertEqual(winner(dict(best=[b, a]), [1]), b)

    def test_shared_upper_bound(self):
        rows = [
            dict(group="a", marks=dict(text=[1 - i], numeric=[i], latent=[1]), op=i * 2)
            for i in [0, 1]
        ]
        counts = branch(rows)
        self.assertEqual((counts["shared"], counts["possible"], counts["conflict"]), (1, 2, 1))

    def test_probe_order(self):
        for n in (2, 4):
            q, order = pair(9, n)
            for k in range(4):
                a, coef = expected(q[k], order, k)
                b, other = expected(q[k + 4], order, k)
                self.assertEqual(coef, other)
                self.assertEqual(b - a, sum(t * 3**i for i, t in enumerate(coef[1:])))

    def test_new_reader(self):
        self.assertIsNone(build(row("It rains.", "Why?")))
        case, opts = build(row("A has 2 apples. B has 3 apples.", "How many in total?"))
        self.assertEqual([x[0] for x in opts[:5]], ["2", "3", "5", "1", "6"])
        self.assertTrue(all(0 < a < len(case["cues"]) for _, a, _, _ in case["paths"]))
        self.assertTrue(correct("1.2345", "1.235"))
        self.assertFalse(correct("3 units", "3"))
