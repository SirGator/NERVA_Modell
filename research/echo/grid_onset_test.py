"""E13. Compare actual identity probes at their original offsets with both projected motor values."""
from copy import deepcopy
import unittest

from . import grid_audit, grid_onset


class Onset(unittest.TestCase):
    def test_exact_early_positions(self):
        view = grid_audit.probes(7813)
        rows = [dict(cue=c,sent="a",net=dict(drive=[0.1,0.2])) for c in view]
        expected = {c:dict(sent="a",drive=[0.1,0.2]) for c in "ad"}
        grid_onset.verify(rows,expected,view)
        for key in "ad":
            different = deepcopy(rows)
            different[view.index(key)]["net"]["drive"][0] += 1e-8
            with self.assertRaises(ValueError):
                grid_onset.verify(different,expected,view)
        with self.assertRaises(ValueError):
            grid_onset.verify(rows[::-1],expected,view)
