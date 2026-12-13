import unittest

import numpy as np

from . import located_trace as check


class LocatedTest(unittest.TestCase):
    def setUp(self):
        self.trace=check.Located()

    def step(self, values, optical=True, copy=False, quiet=True):
        self.trace.quiet=quiet
        view,stats=self.trace.transition(np.asarray(values,dtype=np.uint64),optical,copy)
        return view.tolist(),stats

    def test_overlap_coordinates_and_bit_order(self):
        gray=np.full((8,9),72,dtype=np.int16)
        gray[0,0]=71
        gray[7,8]=0
        grid=check.fields(gray)
        self.assertEqual(grid.tolist(),[[1,1<<63]])
        self.assertEqual(check.locations(grid,1<<63),[[1,0]])
        self.assertEqual(check.pool(grid),{(0,1),(0,1<<63)})

    def test_multiple_changes_and_return(self):
        self.step([0,2])
        self.step([3,5],copy=True)
        self.assertEqual(self.step([7,2],copy=True)[1]["marked"],1)
        self.step([7,2],False)
        self.assertEqual(self.step([7,2],False)[1]["mature"],1)
        self.assertEqual(self.step([7,2],False)[0],[7,2])
        self.assertEqual(self.step([7,2],quiet=False)[0],[7,2])
        self.assertEqual(self.step([7,6])[0],[0,6])
        self.assertEqual(self.step([0,6])[1]["marked"],0)

    def test_uninterrupted_confirmation_and_external_change(self):
        self.step([2])
        self.step([3],copy=True)
        self.step([3],False)
        self.assertEqual(self.step([3])[0],[3])
        self.assertEqual(self.step([3],False)[1]["mature"],0)
        self.step([3],False)
        view,stats=self.step([5])
        self.assertEqual(view,[5])
        self.assertEqual(stats["marked"],0)

    def test_identical_pattern_at_new_location_survives_pooling(self):
        self.step([2,4,8])
        self.step([6,4,8],copy=True)
        self.step([6,4,8],False)
        self.step([6,4,8],False)
        view,stats=self.step([6,6,8])
        self.assertEqual(view,[2,6,8])
        self.assertEqual(stats["projected"],1)
        self.assertEqual(check.pool(np.array(view)),{(0,2),(0,6),(0,8)})


if __name__=="__main__":
    unittest.main()
