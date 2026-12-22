import unittest

from .motion_order import reversals


class MotionOrderTests(unittest.TestCase):
    def test_isolated_and_consecutive_reversals(self):
        self.assertEqual(reversals([]), (0, 0, 0))
        self.assertEqual(reversals([(1, 0), (-1, 0), (0, 2), (0, -2)]), (2, 0, 1))
        self.assertEqual(reversals([(1, 0), (-1, 0), (1, 0), (-1, 0)]), (3, 3, 3))

    def test_opposite_directions_at_different_distances_do_not_return(self):
        self.assertEqual(reversals([(10, 0), (-4, 0)]), (0, 0, 0))
