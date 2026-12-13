from copy import deepcopy
import unittest

from . import relay_history as h


class RelayHistoryTests(unittest.TestCase):
    def test_only_one_blocked_l_pulse(self):
        rows = [dict(i=i, image="same", sensor="same", executed=[], external=[], perturb=[],
                     task=8, role="observe" if i == 188 else "own", sent=["l"] if i == 200 else [])
                for i in range(136,201)]
        windows = [dict(arrivals=[0], fired=[]) for _ in rows]
        partner, other = deepcopy(rows), deepcopy(windows)
        partner[-1]["sent"] = ["spc"]
        other[52]["fired"] = [h.L]
        self.assertEqual(h.exchange(rows, windows, partner, other), other)
        self.assertEqual(h.exchange(partner, other, rows, windows), windows)
        self.assertEqual(windows[52]["fired"], [])
        for field in ("fired", "arrivals"):
            bad = deepcopy(other)
            bad[53][field] = [1]
            with self.assertRaises(ValueError):
                h.exchange(rows, windows, partner, bad)
        partner[-2]["sent"] = ["a"]
        with self.assertRaises(ValueError):
            h.exchange(rows, windows, partner, other)

    def test_order_count_then_early_then_arrivals_and_exact_tie(self):
        ticks = [dict(motor=[0]*29) for _ in range(32)]
        arrivals = [[0]*29 for _ in range(32)]
        ticks[3]["motor"][:2] = [1,1]
        self.assertIsNone(h.ranks(ticks, arrivals)["winner"])
        arrivals[3][1] = 100
        self.assertEqual(h.ranks(ticks, arrivals)["winner"], "d")
        ticks[1]["motor"][0], ticks[3]["motor"][0] = 1,0
        self.assertEqual(h.ranks(ticks, arrivals)["winner"], "a")
        ticks[4]["motor"][1] = 1
        self.assertEqual(h.ranks(ticks, arrivals)["winner"], "d")

    def test_swap_changes_exactly_one_scalar(self):
        a = [dict(intrinsic_current=1.5, membrane_potential=0.1) for _ in range(29)]
        b = [dict(intrinsic_current=3.0, membrane_potential=0.2) for _ in range(29)]
        c = h.swap_current(a,b)
        self.assertEqual(c[h.L], dict(intrinsic_current=3.0, membrane_potential=0.1))
        self.assertEqual([i for i in range(29) if c[i] != a[i]], [h.L])


if __name__ == "__main__":
    unittest.main()
