import json
import unittest

import numpy as np

from . import spacing_predict as p
from .dendrite import Dendrites


class SpacingPredictTest(unittest.TestCase):
    def test_symmetric_terms_keep_odd_halves(self):
        cn, cw, dn, dw = np.zeros((4, p.G), dtype=np.int64)
        cn[0], cw[0], dn[0], dw[0] = 2, 1, 1, 0
        cn[-1], cw[-1], dn[-1], dw[-1] = -4, 3, -2, -2
        r = p.interaction(cn, cw, dn, dw)
        self.assertEqual(r["channels"]["R4"],
                         dict(NN=2, WW=0, interaction=2, twice_coeff=1, twice_center=3))
        self.assertEqual(r["channels"]["D96"],
                         dict(NN=8, WW=-6, interaction=14, twice_coeff=28, twice_center=0))
        self.assertEqual(r["interaction"], 16)
        swapped = p.interaction(cw, cn, dw, dn)
        for key in ("interaction", "twice_coeff", "twice_center"):
            self.assertEqual(swapped[key], -r[key])

    def test_equal_factors_and_bounds(self):
        c = np.full(p.G, p.BOUND, dtype=np.int64)
        d = np.full(p.G, 2, dtype=np.int64)
        self.assertEqual(p.interaction(c, c, d, d//2)["twice_coeff"], 0)
        self.assertEqual(p.interaction(c, -c, d, d)["twice_center"], 0)
        for args in ((c+1, c, d, d), (c, c, d, d+1), (c, c, d, d[:2]), (c, c, d, d.astype(float))):
            with self.assertRaises(ValueError):
                p.interaction(*args)

    @staticmethod
    def fixture():
        q = np.zeros((8, p.G), dtype=np.int64)
        q[:, 0] = [2, 0, 1, 4, 0, 1, 2, 4]
        models = {}
        for arm, mean, offset in (("NN", 1, 1), ("WW", 2, 2), ("RR", 1, -1)):
            d = Dendrites()
            d.n = p.N
            d.sx[0] = p.N*mean
            d.sz[:] = 1
            d.sxz[:, 0] = mean+offset
            models[arm] = d
        return q, models

    def test_eight_frames_all_cells_and_zero_as_slow(self):
        q, models = self.fixture()
        r = json.loads(p.journal.compact(p.analyze(q, models)))
        for i, t in enumerate(p.TASKS):
            for arm, mean, gain in (("NN", 1, p.N), ("WW", 2, 2*p.N), ("RR", 1, -p.N)):
                self.assertEqual(p.lookup(r, arm, t), [gain*int(np.sign(q[i, 0]-mean))]*p.K)
        self.assertEqual(len(r["interaction"]), 8)
        self.assertEqual(len(r["reverse"]), 16)
        for row in r["interaction"]:
            self.assertEqual(2*row["interaction"], row["twice_coeff"]+row["twice_center"])
            self.assertEqual(row["interaction"], row["NN"]-row["WW"])
        self.assertEqual(r["interaction"][0]["interaction"], 0)
        self.assertNotEqual(r["interaction"][0]["twice_center"], 0)
        for row in r["reverse"]:
            self.assertEqual(row["switch"], row["task"] not in (80, 83))
            if not row["switch"]:
                self.assertTrue(row["NN_slow"] and row["RR_slow"])
        for arm, task in (("NN", 77), ("WW", 86), ("AA", 78)):
            with self.assertRaises(ValueError):
                p.lookup(r, arm, task)

    def test_invalid_binary_checkpoint(self):
        q, models = self.fixture()
        models["RR"].sz[0] = p.N+1
        with self.assertRaises(ValueError):
            p.analyze(q, models)


if __name__ == "__main__":
    unittest.main()
