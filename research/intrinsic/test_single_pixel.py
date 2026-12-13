from collections import Counter
import unittest

import numpy as np

from . import single_pixel as p


class PixelTest(unittest.TestCase):
    def test_partition_covers_every_feasible_signed_change(self):
        for grid in (np.full((5,7),75,np.int16),
                     np.array([[0,71,72,81],[82,153,72,80],[0,152,100,103]],np.int16)):
            count = Counter()
            for y,x in np.ndindex(grid.shape):
                for sign in (-1,1):
                    alt = grid.copy()
                    alt[y,x] += 72*sign
                    if 0 <= alt[y,x] <= 153:
                        count[tuple(p.patterns(grid,alt))] += 1
            cases = list(p.classes(grid))
            self.assertEqual(len(cases),len(count))
            self.assertEqual({tuple(c["active"]):c["count"] for c in cases},count)

    def test_boundary_and_polarity(self):
        grid = np.full((4,4),75,np.int16)
        self.assertEqual(p.single(grid,1,1,1),[1 << j for j in range(9)])
        self.assertEqual(p.single(grid,0,0,-1),[513,514,520,528])
        self.assertEqual(len(p.single(grid,0,2,1)),6)
        with self.assertRaises(ValueError):
            p.single(np.zeros((4,4),np.int16),1,1,-1)

    def test_fresh_branches_and_repair(self):
        model = p.Guarded()
        glyph = list(range(1,11))
        model.step(glyph,2)
        old = model.w.copy()
        for active,n in (([1,2],2),([12],1)):
            case = p.change(model,2,active,glyph)
            self.assertFalse(case["after"]["correct"])
            self.assertEqual(len(case["repair"]),n)
            self.assertTrue(case["repair"][-1]["correct"])
            np.testing.assert_array_equal(old,model.w)
        model.step(glyph,2)
        self.assertTrue(p.change(model,2,[12],glyph)["after"]["correct"])
        result = p.challenge(model,2,glyph,np.full((4,5),75,np.int16))
        self.assertEqual((len(result["cases"]),result["loss_classes"]),(18,0))

    def test_protection_cost_and_above_boundary(self):
        signal = p.weak_signal()
        self.assertTrue(all(v["correct"] for v in signal["Guarded"]))
        self.assertFalse(any(v["correct"] for v in signal["AboveNine"]))
        model = p.AboveNine()
        target = list(range(1,11))
        model.step(target,0)
        self.assertTrue(p.probe(model,0,target)["correct"])
        model.step(target,None)
        self.assertEqual(int(model.w.sum()),10)


if __name__ == "__main__":
    unittest.main()
