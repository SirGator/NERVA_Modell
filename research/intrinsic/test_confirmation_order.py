"""H190. Permutation coverage, clean boundaries and binary thresholding."""
from itertools import permutations
import unittest
from unittest.mock import patch

import numpy as np
from . import confirmation_order as experiment


class Ordering(unittest.TestCase):
    def test_schedules(self):
        names = experiment.schedules()
        self.assertEqual(len(names),8)
        self.assertEqual(set(names), {"NNNN","RRRR"} | {"".join(s) for s in permutations("NNRR")})

    def test_boundary_and_lag(self):
        w = np.array([[1,0,1],[0,1,1]])
        with patch.object(experiment.exp,"image",side_effect=lambda x: x*10), \
             patch.object(experiment.exp,"patterns",side_effect=lambda x,y:[x,y]) as pattern:
            values = list(experiment.observations(0,w,[1,2]))
        self.assertEqual([p.args for p in pattern.call_args_list],[(0,1),(1,2)])
        self.assertEqual([x for x,_ in values],[0,10])
        self.assertEqual([z.tolist() for _,z in values],[[0,0],[0,1]])
