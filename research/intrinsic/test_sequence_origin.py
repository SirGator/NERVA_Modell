import unittest

import numpy as np

from . import sequence_origin as s


class SequenceOriginTest(unittest.TestCase):
    def test_overlap_distinguishes_hit_count_and_selectivity(self):
        fields = list(range(8))
        w = np.array([4, 3, 2, 1, 1, 1, 1, 1, 0])
        exact = s.overlap(w, fields)
        self.assertEqual((exact["matching"], exact["strengthened"], exact["drive"]), (8, 3, 8))
        self.assertTrue(exact["fired"])
        w[-1] = 1
        wide = s.overlap(w, fields)
        self.assertEqual((wide["matching"], wide["extra"], wide["drive"]), (8, 1, -8))
        self.assertFalse(wide["fired"])
        w[0] = 0
        self.assertEqual(s.overlap(w, fields)["missing"], 1)

    def test_empty_and_malformed_patterns(self):
        w = np.zeros(32)
        self.assertFalse(s.overlap(w, [])["fired"])
        for active in ([-1], [1, 1], [32]):
            with self.assertRaises(ValueError):
                s.overlap(w, active)

    def test_initial_physical_feedback_is_branch_specific(self):
        mask = np.zeros((len(s.k.PORTS), 1024), dtype=bool)
        grid = np.zeros((3, 3), dtype=np.int16)
        copied = s.k.PORTS.index("e")
        drive = [0]*len(mask)
        drive[copied] = -128
        net = dict(local=dict(active=[], drive=drive, fired=[], contacts=0, coupled=True,
                              up=0, down=0, formed=0, removed=0),
                   dendritic=dict(excitation=[0]*len(mask)),
                   bins=[dict(copy=[key == "e" for key in s.k.PORTS])])
        self.assertEqual(s.check_local(mask, grid, grid, ["e"], net), [])
        for previous in (["k"], []):
            with self.assertRaises(ValueError):
                s.check_local(mask, grid, grid, previous, net)

    def test_majority_is_checked_independently_of_local_spikes(self):
        mask = np.zeros((len(s.k.PORTS), 1024), dtype=bool)
        old = np.zeros((5, 5), dtype=np.int16)
        now = old.copy()
        now[2, 2] = 100
        fields = s.patterns(old, now)
        mask[0, fields[:5]] = True
        net = dict(local=dict(s.local(mask, fields, None), active=fields, contacts=5,
                              coupled=True, up=0, down=0, formed=0, removed=0),
                   dendritic=dict(excitation=[1]+[0]*(len(mask)-1)), bins=[dict(copy=[False]*len(mask))])
        self.assertEqual(s.check_local(mask, old, now, [], net), [])
        net["dendritic"]["excitation"][0] = 0
        with self.assertRaises(ValueError):
            s.check_local(mask, old, now, [], net)


if __name__ == "__main__":
    unittest.main()
